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

  // ---- 6. Building together (stage 1: the local server, the room's events, the snapshot, BT16 to BT18; stage 2: the
  //      controls, names, Builders, arriving apart, Remove, the cap, the gateway trip, BT6 to BT12 and BT19 to BT25) ----
  // In a Raku room whose host shares the tile live, the copies of this tile build in one world. There is no game server:
  // each copy plays a small Classic-protocol server for its own game (below), so the game runs in its ordinary
  // multiplayer mode with ClassiCube's protocol unchanged, reached through the same connection point a real server would
  // be (Module.tileNet). Behind that server, each copy turns what its game does into room events and back, in the room's
  // `live` envelope (rooms-live-tiles-plan.md, L1 to L8; live-talk.js's wire, written out here because this page isn't a
  // module). The room numbers every message in one order for everyone (yours come back too), and every copy applies the
  // same events in that order, so every copy holds the same world: no referee, no host flag (the Pong way).
  //
  // How a copy gets into a session (BT16): the game picks single-player or multiplayer as it starts, so the patch
  // (CC_TILE_TOGETHER) lets this page switch the running game: _Tile_TogetherJoin connects it to this page's server,
  // _Tile_TogetherLeave puts it back on its own, and the page then opens the session's world as it stands. The page
  // learns about the room only from the `live` messages; the host's welcome `server` stays the way to a real server.
  // Stage 2's controls (BT20): one wide button under the pause menu's six and in the touch "..." screen (Build together...,
  // Join sam..., Building together...), opening one screen the game draws from what this page says (Module.tileTogether,
  // below): Build together, Join (Save and join), the session (Remove, Change Builder, Leave) and the Builder row. The top-
  // right status lines tell a player in the room that someone is building. Stage 1's hook stays for the checks:
  // window.__blocksTogether.start() / .join() / .leave().
  //
  // The events (BT18), the `data` of each live message:
  //   { t: 'start', name, size, who, signed, b, uri?, recipe? }  the first in the order while no session is going wins;
  //                                       its number is the session's world number w, carried by every later event;
  //                                       recipe: the starter's world's recipe, when the tile rolled it (Mandala Blocks, MT4)
  //   { t: 'join', w, who, signed, b } / { t: 'leave', w }
  //   { t: 'here', w, name, starter, names, signed, b, order, uri?, recipe? }  the copies in a session, when someone new arrives in
  //                                       the room (the room keeps nothing, so a newcomer learns of a session going on
  //                                       this way); names, signed, b: by room id; order: the members by when they joined
  //   { t: 'look', w, b }                 a new Builder picked in the session (b: 1 to 6)
  //   { t: 'remove', w, who }             the session's owner removes someone (BT9): every copy ignores them from then on
  //   { t: 'saved', w, uri, title, first? } the session's world saved in place (BT26); first: the session's owner saved a
  //                                       session that had no address yet, so every copy takes this one (private worlds
  //                                       stage 3, S3-6: the session-address fix)
  //   { t: 'trip', w, to, uri, arrive? }  the owner's gateway trip (BT10): everyone's 5 seconds' warning
  //   { t: 'go', w, uri, name, arrive? }  then the trip itself: its number is the new world number; each copy fetches the
  //                                       world through its own host (world-fetch) and arrives through that gateway
  //   { t: 'b', w, c: [x, y, z, id, ...] }   block changes, about every tenth of a second (air is 0)
  //   { t: 'm', w, p: [x, y, z, yaw, pitch] } where the sender is, about 5 a second, in the protocol's own units
  //   { t: 'c', w, text }                 a line of chat
  //   { t: 'offer', w, for }              a copy in the session offering a newcomer the world; the first in the order sends
  //   { t: 'snap', w, for, upto, i, of, len, sha, bytes } the world as a gzipped ClassicWorld file in pieces (base64);
  //                                       upto: the offer's number (events after it are applied after the world arrives)
  // `who` is the sender's player name (the welcome's username, as the game shows it), shown white when `signed` (a signed-
  // in handle) and grey when typed (BT6); `b` the sender's Builder, 1 to 6 (BT12). The session's owner is the starter
  // while they're in it, then whoever has been in it longest (BT4, BT9). At most 6 build at once (BT8): a join past that
  // is ignored by every copy, and movement steps down as the session fills.
  // Movement and the pieces stay inside the room's allowance (10 a second, bursts of 30) with a few kept back, so a
  // block change or a join is never refused (Pong's B3); the pieces keep to about half the room's 128 KB a second.
  //
  // Private worlds (Raku's private worlds stage 3, claude/blocks-private-worlds-stage3-scope.md, S3-1 to S3-8): a session
  // whose world's address is an `at:space/…` address is private. Before joining one, this copy asks its own host
  // (may-join { uri } → may-join { uri, ok, by }), which answers yes only when this person's own sign-in can open the
  // world (its builder, or someone they added). Until it says yes, the session's world isn't named here ("a private
  // world"), Join rests ("This world is private"), and "Sam saved …" isn't shown. The session's live messages still reach
  // every copy in the room (the room carries them to everyone): this is the honest copy's gate, not a lock (S3-1). A gateway
  // trip into a private world asks again for the destination; a copy whose host can't fetch it (world-fetch-failed with
  // reason 'private') plays on alone, told why. session-info tells this copy's host what it needs for the add box, the
  // trip warning and Remove (the session's address, whether this copy leads it, who's building); session-remove from the
  // host asks the session's owner to remove someone by name (S3-8). The hello says `together: 2` so a host knows this page
  // keeps the gate.
  var together = (function () {
    var LIVE_UP = 'tiles-protocol-up-live-payload', LIVE_DOWN = 'tiles-protocol-down-live-payload', LIVE_V = 1;
    var LOCAL_HOST = 'together.blocks.local', LOCAL_PORT = 25565;
    var MAX_JSON = 15 * 1024;              // a message's data as JSON, under the room's 16 KB
    var RATE = 10, BURST = 30;             // the room's allowance per copy (L6), kept here too
    var KEEP_MOVE = 6, KEEP_SNAP = 3;      // tokens kept back from movement and from the pieces
    var BLOCK_MS = 100, MOVE_MS = 200, SNAP_MS = 200, DRAW_MS = 50;
    var PIECE = 9 * 1024;                  // bytes of world a piece: 12 KB as base64, 5 a second, about 60 KB a second
    var MAX_CHANGES = 1000;                // a block message: at most 1000 changes (about 12 KB as JSON)
    var WAIT_MS = 5000, TRIES = 3;         // a newcomer asks again after 5 s without progress, at most 3 times
    var RESEND_MS = 3000;                  // a block message not back in the order after 3 s goes again
    var CHAT_MAX = 192;
    var MAX_BUILDING = 6;                  // BT8: a seventh sees "This session is full (6 building)"
    var BUILDERS = 6;                      // BT12: the Builders that ship in the tile (static/builders.bin)
    var ARRIVE_APART = 4;                  // BT19: a newcomer lands about four blocks from the session's owner
    var TRIP_S = 5;                        // BT10: everyone's warning before the owner's gateway trip
    var FETCH_MS = 20000, SAVE_MS = 20000; // the host's answers to world-fetch and save-quietly, at the latest
    var ACCESS_MS = 15000;                 // the host's answer to may-join, at the latest (none: not added)
    var PRIVATE_NAME = 'a private world';  // a private session's world as someone not (yet) let in sees it (S3-3)
    var SAVE_PATH = 'together.cw';         // the game writes the world a session starts from here (outside maps/)
    var BUILTIN_MAX = 65;                  // blocks 0 to 65 need no definition (CustomBlocks, level 1)
    var now = function () { return (window.performance && performance.now) ? performance.now() : Date.now(); };

    var live = { mode: 'none', you: null, here: [] };   // mode 'room' once a page has said who's here
    var S = null;          // the session, as every copy in the room sees it from the order
    var me = { status: 'alone' };   // alone | starting | joining | loading | in
    var model = null;      // the session's world (this copy's copy), once in
    var server = null;     // the connection from this copy's game, once in
    var stats = { skins: 0, sent: 0, limits: [], held: 0, piecesSent: 0, piecesGot: 0, joins: 0, joinMs: null, maxJson: 0, snapSent: [], rtt: [] };

    // ---- the live envelope ----
    function livePost(payload) {
      if (!host) return;
      payload.v = LIVE_V;
      try { host.postMessage({ action: LIVE_UP, payload: payload }, '*'); } catch (e) { }
    }
    window.addEventListener('message', function (ev) {
      if (!host || ev.source !== host) return;
      var d = ev.data;
      if (!d || d.action !== LIVE_DOWN || !d.payload || d.payload.v !== LIVE_V) return;
      var p = d.payload;
      if (p.kind === 'presence') {
        if (typeof p.you !== 'string' || !Array.isArray(p.here)) return;
        live.mode = 'room'; live.you = p.you;
        live.here = p.here.filter(function (x) { return typeof x === 'string'; });
        onPresence(Array.isArray(p.joined) ? p.joined.filter(function (x) { return typeof x === 'string'; }) : []);
      } else if (p.kind === 'message' && live.mode === 'room') {
        onMessage(p.n, p.from, p.data);
      } else if (p.kind === 'limit') {
        stats.limits.push(String(p.reason || ''));
      }
    });
    livePost({ kind: 'hello' });
    setTimeout(function () { if (live.mode === 'none') livePost({ kind: 'hello' }); }, 500);

    // the room's allowance, kept here so nothing this copy sends is refused
    var tokens = BURST, tokensAt = now();
    function tokensNow() { var t = now(); tokens = Math.min(BURST, tokens + (t - tokensAt) * RATE / 1000); tokensAt = t; return tokens; }
    function send(data, keep) {
      if (live.mode !== 'room') return false;
      if (tokensNow() < 1 + (keep || 0)) return false;
      var text = JSON.stringify(data);
      var bytes = new TextEncoder().encode(text).length;
      if (bytes > MAX_JSON) { console.warn('together: a message too big to send (' + bytes + ')'); return true; }
      stats.maxJson = Math.max(stats.maxJson, bytes);
      tokens -= 1; stats.sent++;
      livePost({ kind: 'send', data: data });
      return true;
    }
    var urgent = [];     // start, join, offer, leave, chat: sent first, in the order made
    function sendSoon(data) { urgent.push(data); pump(); }

    // ---- helpers ----
    function cleanWho(n) { n = String(n || '').replace(/[^A-Za-z0-9_.]/g, '').slice(0, 16); return n || DEFAULT_NAME; }
    function cleanText(t, max) {
      return String(t || '').replace(/[\u0000-\u001f\u007f]/g, ' ').replace(/&(?=[0-9A-Za-z])/g, '')
        .replace(/[^ -~]/g, '?').slice(0, max);
    }
    function myName() { return cleanWho(welcome && welcome.username); }
    function mySigned() { return !!(welcome && welcome.signedIn === true); }
    var myBuilder = null;   // 1 to 6 once picked (the welcome's remembered one, else the next free when joining)
    function cleanBuilder(b) { return isInt(b) && b >= 1 && b <= BUILDERS ? b : null; }
    // the name as the game shows it: white for a signed-in handle, grey for a typed name (BT6; ClassiCube's &f and &7)
    function shown(id) {
      if (!S) return DEFAULT_NAME;
      return (S.signed[id] ? '&f' : '&7') + (S.names[id] || DEFAULT_NAME);
    }
    function plainName(id) { return (S && S.names[id]) || 'Someone'; }
    // the session's owner (BT4, BT9): the starter while in it, then whoever has been in it longest
    function ownerId() {
      if (!S) return null;
      if (S.members[S.starter]) return S.starter;
      for (var i = 0; i < S.order.length; i++) if (S.members[S.order[i]]) return S.order[i];
      return null;
    }
    function memberCount() { return S ? Object.keys(S.members).length : 0; }
    function memberIds() {   // in the order they joined
      if (!S) return [];
      var out = S.order.filter(function (id) { return S.members[id]; });
      Object.keys(S.members).forEach(function (id) { if (out.indexOf(id) < 0) out.push(id); });
      return out;
    }
    function addMember(id, who, signed, b) {
      S.members[id] = true; S.names[id] = cleanWho(who); S.signed[id] = signed === true; S.builder[id] = cleanBuilder(b) || 1;
      if (S.order.indexOf(id) < 0) S.order.push(id);
    }
    function newSession(w, starter, name, uri, recipe) {
      return { w: w, starter: starter, members: {}, names: {}, signed: {}, builder: {}, order: [], offers: {}, pos: {},
        removed: {}, name: cleanText(name, 64), uri: typeof uri === 'string' ? uri.slice(0, 512) : null, trip: null,
        recipe: cleanRecipe(recipe) };
    }
    // a rolled world's recipe as it travels in start and here (MT4): only the lexicon's four fields, small and plain, or
    // null (a world that wasn't rolled; Raku checks it again before writing it)
    function cleanRecipe(r) {
      if (!r || typeof r !== 'object' || typeof r.generator !== 'string' || !isInt(r.version)) return null;
      var out = { generator: r.generator.slice(0, 32), version: r.version };
      if (isInt(r.seed) && r.seed >= 0 && r.seed <= 2147483647) out.seed = r.seed;
      if (r.choices && typeof r.choices === 'object') {
        var c = {}, keys = Object.keys(r.choices).slice(0, 16);
        keys.forEach(function (k) {
          var v = r.choices[k];
          if (typeof v === 'string') c[String(k).slice(0, 32)] = v.slice(0, 64);
          else if (isInt(v)) c[String(k).slice(0, 32)] = v;
        });
        out.choices = c;
      }
      return out;
    }
    // what the page around this code offers (Mandala Blocks: its recipe, closing its own screens): an optional object
    // `togetherPage` in the page, read when needed; a page without it (Thunderbird Blocks) builds together as before
    function pageHook(name) {
      var p = typeof togetherPage !== 'undefined' ? togetherPage : null;
      return p && typeof p[name] === 'function' ? p[name] : null;
    }
    // ---- private worlds (S3-1, S3-3): may this person join, and see the world's name? Asked of this copy's own host ----
    var access = {};       // address → { state: 'asking' | 'yes' | 'no', by, timer }
    function isPrivateUri(u) { return typeof u === 'string' && u.indexOf('at:space/') === 0; }
    function sessionPrivate() { return !!(S && isPrivateUri(S.uri)); }
    // 'yes' for the world this copy has open itself (its own host opened it: the builder or someone added), else the
    // host's last answer ('asking' while it's on its way; 'no' without a Raku host)
    function accessOf(uri) {
      if (!isPrivateUri(uri)) return 'yes';
      if (uri === worldUri) return 'yes';
      var a = access[uri];
      return a ? a.state : null;
    }
    function askAccess(uri, again) {
      if (!isPrivateUri(uri) || uri === worldUri) return;
      var a = access[uri];
      if (a && (a.state === 'asking' || a.state === 'yes' || (a.state === 'no' && !again))) return;
      if (!(welcome && welcome.host === 'raku')) { access[uri] = { state: 'no', by: a ? a.by : null }; return; }
      var entry = access[uri] = { state: 'asking', by: a ? a.by : null };
      post('may-join', { uri: uri });
      entry.timer = setTimeout(function () {
        if (access[uri] === entry && entry.state === 'asking') { entry.state = 'no'; statusShown = null; uiVersion++; }
      }, ACCESS_MS);
    }
    function mayJoinAnswer(m) {
      if (!m || typeof m.uri !== 'string') return;
      var a = access[m.uri];
      if (!a) return;
      clearTimeout(a.timer);
      a.state = m.ok === true ? 'yes' : 'no';
      if (typeof m.by === 'string' && m.by) a.by = cleanWho(m.by);
      statusShown = null; uiVersion++;
    }
    function canSee() { return !S || accessOf(S.uri) === 'yes'; }
    function sessionTitle() { return canSee() ? S.name : PRIVATE_NAME; }

    // the next Builder nobody in the session uses (twins allowed when all six are taken; BT21)
    function nextFree() {
      var used = {};
      if (S) Object.keys(S.members).forEach(function (id) { if (id !== live.you) used[S.builder[id]] = true; });
      for (var b = 1; b <= BUILDERS; b++) if (!used[b]) return b;
      return 1;
    }
    function isInt(v) { return typeof v === 'number' && isFinite(v) && Math.floor(v) === v; }
    function b64(u8) {
      var s = '';
      for (var i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
      return btoa(s);
    }
    function unb64(s) {
      var bin = atob(s), u = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
      return u;
    }
    function streamThrough(u8, ts) {
      var stream = new Blob([u8]).stream().pipeThrough(ts);
      return new Response(stream).arrayBuffer().then(function (b) { return new Uint8Array(b); });
    }
    function gunzip(u8) { return streamThrough(u8, new DecompressionStream('gzip')); }
    function gzip(u8)   { return streamThrough(u8, new CompressionStream('gzip')); }

    // SHA-256 (the snapshot's check), written out so it works in any frame (crypto.subtle needs a secure context)
    var SHA_K = [0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,
      0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,
      0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
      0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,
      0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,
      0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2];
    function sha256(u8) {
      var n = u8.length, total = ((n + 9 + 63) >> 6) << 6, m = new Uint8Array(total);
      m.set(u8); m[n] = 0x80;
      var bits = n * 8, dv = new DataView(m.buffer);
      dv.setUint32(total - 8, Math.floor(bits / 0x100000000)); dv.setUint32(total - 4, bits >>> 0);
      var h = [0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19], w = new Array(64);
      for (var off = 0; off < total; off += 64) {
        for (var i = 0; i < 16; i++) w[i] = dv.getUint32(off + i * 4);
        for (i = 16; i < 64; i++) {
          var a0 = w[i - 15], a1 = w[i - 2];
          var s0 = ((a0 >>> 7) | (a0 << 25)) ^ ((a0 >>> 18) | (a0 << 14)) ^ (a0 >>> 3);
          var s1 = ((a1 >>> 17) | (a1 << 15)) ^ ((a1 >>> 19) | (a1 << 13)) ^ (a1 >>> 10);
          w[i] = (w[i - 16] + s0 + w[i - 7] + s1) | 0;
        }
        var A = h[0], B = h[1], C = h[2], D = h[3], E = h[4], F = h[5], G = h[6], H = h[7];
        for (i = 0; i < 64; i++) {
          var S1 = ((E >>> 6) | (E << 26)) ^ ((E >>> 11) | (E << 21)) ^ ((E >>> 25) | (E << 7));
          var t1 = (H + S1 + ((E & F) ^ (~E & G)) + SHA_K[i] + w[i]) | 0;
          var S0 = ((A >>> 2) | (A << 30)) ^ ((A >>> 13) | (A << 19)) ^ ((A >>> 22) | (A << 10));
          var t2 = (S0 + ((A & B) ^ (A & C) ^ (B & C))) | 0;
          H = G; G = F; F = E; E = (D + t1) | 0; D = C; C = B; B = A; A = (t1 + t2) | 0;
        }
        h[0] = (h[0] + A) | 0; h[1] = (h[1] + B) | 0; h[2] = (h[2] + C) | 0; h[3] = (h[3] + D) | 0;
        h[4] = (h[4] + E) | 0; h[5] = (h[5] + F) | 0; h[6] = (h[6] + G) | 0; h[7] = (h[7] + H) | 0;
      }
      return h.map(function (x) { return ('0000000' + (x >>> 0).toString(16)).slice(-8); }).join('');
    }

    // ---- the world file: NBT read and written back exactly (only the blocks change) ----
    function nbtRead(u8) {
      var dv = new DataView(u8.buffer, u8.byteOffset, u8.byteLength), at = 0;
      function str() { var len = dv.getUint16(at); at += 2; var s = u8.subarray(at, at + len); at += len; return s; }
      function payload(t) {
        var v, len, i;
        switch (t) {
          case 1: v = dv.getInt8(at); at += 1; return v;
          case 2: v = dv.getInt16(at); at += 2; return v;
          case 3: v = dv.getInt32(at); at += 4; return v;
          case 4: v = u8.slice(at, at + 8); at += 8; return v;
          case 5: v = u8.slice(at, at + 4); at += 4; return v;
          case 6: v = u8.slice(at, at + 8); at += 8; return v;
          case 7: len = dv.getInt32(at); at += 4; v = u8.slice(at, at + len); at += len; return v;
          case 8: return str().slice();
          case 9: {
            var et = dv.getUint8(at); len = dv.getInt32(at + 1); at += 5;
            var list = [];
            for (i = 0; i < len; i++) list.push(payload(et));
            return { et: et, list: list };
          }
          case 10: {
            var tags = [];
            for (;;) {
              var tt = dv.getUint8(at); at += 1;
              if (tt === 0) break;
              var name = str().slice();
              tags.push({ t: tt, n: name, v: payload(tt) });
            }
            return tags;
          }
          case 11: len = dv.getInt32(at); at += 4; v = { count: len, raw: u8.slice(at, at + len * 4) }; at += len * 4; return v;
          case 12: len = dv.getInt32(at); at += 4; v = { count: len, raw: u8.slice(at, at + len * 8) }; at += len * 8; return v;
        }
        throw new Error('NBT: tag ' + t);
      }
      var t = dv.getUint8(at); at += 1;
      if (t !== 10) throw new Error('NBT: not a compound');
      var name = str().slice();
      return { t: 10, n: name, v: payload(10) };
    }
    function nbtWrite(root) {
      var parts = [], size = 0;
      function push(u) { parts.push(u); size += u.length; }
      function u8of(n, bytes) { var b = new Uint8Array(bytes), d = new DataView(b.buffer); return { b: b, d: d }; }
      function str(s) { var x = u8of(0, 2); x.d.setUint16(0, s.length); push(x.b); push(s); }
      function payload(t, v) {
        var x, i;
        switch (t) {
          case 1: x = u8of(0, 1); x.d.setInt8(0, v); push(x.b); return;
          case 2: x = u8of(0, 2); x.d.setInt16(0, v); push(x.b); return;
          case 3: x = u8of(0, 4); x.d.setInt32(0, v); push(x.b); return;
          case 4: case 5: case 6: push(v); return;
          case 7: x = u8of(0, 4); x.d.setInt32(0, v.length); push(x.b); push(v); return;
          case 8: str(v); return;
          case 9: x = u8of(0, 5); x.d.setUint8(0, v.et); x.d.setInt32(1, v.list.length); push(x.b);
            for (i = 0; i < v.list.length; i++) payload(v.et, v.list[i]); return;
          case 10:
            for (i = 0; i < v.length; i++) { push(Uint8Array.of(v[i].t)); str(v[i].n); payload(v[i].t, v[i].v); }
            push(Uint8Array.of(0)); return;
          case 11: case 12: x = u8of(0, 4); x.d.setInt32(0, v.count); push(x.b); push(v.raw); return;
        }
      }
      push(Uint8Array.of(10)); str(root.n); payload(10, root.v);
      var out = new Uint8Array(size), at = 0;
      for (var i = 0; i < parts.length; i++) { out.set(parts[i], at); at += parts[i].length; }
      return out;
    }
    var ascii = new TextDecoder('latin1');
    function tagName(tag) { return ascii.decode(tag.n); }
    function child(tags, name) {
      if (!tags) return null;
      for (var i = 0; i < tags.length; i++) if (tagName(tags[i]) === name) return tags[i];
      return null;
    }
    function num(tags, name, dflt) { var t = child(tags, name); return t && typeof t.v === 'number' ? t.v : dflt; }
    function f32(tags, name, dflt) {
      var t = child(tags, name);
      return t && t.t === 5 ? new DataView(t.v.buffer, t.v.byteOffset, 4).getFloat32(0) : dflt;
    }
    function bytesOf(tags, name) { var t = child(tags, name); return t && t.t === 7 ? t.v : null; }

    // Our own blocks (round 8's B2, Tile_AddOurBlocks in the patch), as ClassiCube writes them in a world file; added to a
    // session's world unless the world defines those ids (the patch adds them only in single-player).
    var OUR_LIGHT = { id: 66, name: 'Torch', collide: 0, speed: 1, tex: [96, 96, 96, 96, 96, 96], transmits: 1, sound: 1,
      fullBright: 0x8E, shape: 0, draw: 0, fog: [0, 0, 0, 0], coords: null };
    var OUR_PANES = [
      { id: 67, name: 'Portal pane-NS', collide: 0, speed: 1, tex: [98, 98, 97, 97, 98, 98], transmits: 1, sound: 6,
        fullBright: 0xC6, shape: 16, draw: 3, fog: [0, 0, 0, 0], coords: [7, 0, 0, 9, 16, 16] },
      { id: 68, name: 'Portal pane-WE', collide: 0, speed: 1, tex: [98, 98, 98, 98, 97, 97], transmits: 1, sound: 6,
        fullBright: 0xC6, shape: 16, draw: 3, fog: [0, 0, 0, 0], coords: [0, 0, 7, 16, 16, 9] }];

    function readDef(tags) {
      var id = num(tags, 'ID2', num(tags, 'ID', -1)) & 0xFFFF;
      var tex = bytesOf(tags, 'Textures'), fog = bytesOf(tags, 'Fog'), coords = bytesOf(tags, 'Coords');
      var nameTag = child(tags, 'Name');
      var shape = num(tags, 'Shape', 16) & 0xFF;
      return { id: id, name: nameTag ? ascii.decode(nameTag.v) : 'Block ' + id, collide: num(tags, 'CollideType', 2) & 0xFF,
        speed: f32(tags, 'Speed', 1), tex: tex ? Array.prototype.slice.call(tex, 0, 6) : [1, 1, 1, 1, 1, 1],
        transmits: num(tags, 'TransmitsLight', 0) & 0xFF, sound: num(tags, 'WalkSound', 0) & 0xFF,
        fullBright: num(tags, 'FullBright', 0) & 0xFF, shape: shape, draw: num(tags, 'BlockDraw', 0) & 0xFF,
        fog: fog ? [fog[0] === 0xFF ? 0 : fog[0], fog[1], fog[2], fog[3]] : [0, 0, 0, 0],
        coords: coords ? Array.prototype.map.call(coords.subarray(0, 6), function (b) { return (b << 24) >> 24; }) : null };
    }

    function World(tree, name) {
      var root = tree.v;
      this.tree = tree; this.name = name;
      this.X = num(root, 'X', 0) & 0xFFFF; this.Y = num(root, 'Y', 0) & 0xFFFF; this.Z = num(root, 'Z', 0) & 0xFFFF;
      var arr = child(root, 'BlockArray');
      if (!arr || arr.t !== 7 || arr.v.length !== this.X * this.Y * this.Z || !this.X || !this.Y || !this.Z) throw new Error('not a ClassicWorld file');
      this.blocks = arr.v;
      var sp = child(root, 'Spawn');
      sp = sp ? sp.v : null;
      this.spawn = { x: num(sp, 'X', this.X >> 1) & 0xFFFF, y: num(sp, 'Y', this.Y >> 1) & 0xFFFF, z: num(sp, 'Z', this.Z >> 1) & 0xFFFF,
        yaw: num(sp, 'H', 0) & 0xFF, pitch: num(sp, 'P', 0) & 0xFF };
      var meta = child(root, 'Metadata'), cpe = meta ? child(meta.v, 'CPE') : null;
      cpe = cpe ? cpe.v : null;
      this.defs = {};
      var bd = child(cpe, 'BlockDefinitions');
      if (bd) for (var i = 0; i < bd.v.length; i++) if (bd.v[i].t === 10) { var d = readDef(bd.v[i].v); this.defs[d.id] = d; }
      if (!this.defs[66]) this.defs[66] = OUR_LIGHT;
      if (!this.defs[67] && !this.defs[68]) { this.defs[67] = OUR_PANES[0]; this.defs[68] = OUR_PANES[1]; }
      var cols = child(cpe, 'EnvColors');
      this.colours = [];
      var names = ['Sky', 'Cloud', 'Fog', 'Ambient', 'Sunlight', 'Skybox'];   // the protocol's variables 0 to 5
      for (i = 0; i < names.length; i++) {
        var c = cols ? child(cols.v, names[i]) : null;
        this.colours.push(c ? [num(c.v, 'R', 0xFFFF) & 0xFFFF, num(c.v, 'G', 0xFFFF) & 0xFFFF, num(c.v, 'B', 0xFFFF) & 0xFFFF] : null);
      }
      var asp = child(cpe, 'EnvMapAspect'), app = child(cpe, 'EnvMapAppearance');
      this.props = [];   // [property, value] for SetMapEnvProperty
      if (asp) {
        var a = asp.v;
        if (child(a, 'SideBlock')) this.props.push([0, num(a, 'SideBlock', 7) & 0xFFFF]);
        if (child(a, 'EdgeBlock')) this.props.push([1, num(a, 'EdgeBlock', 8) & 0xFFFF]);
        if (child(a, 'EdgeHeight')) this.props.push([2, num(a, 'EdgeHeight', 0)]);
        if (child(a, 'CloudsHeight')) this.props.push([3, num(a, 'CloudsHeight', 0)]);
        if (child(a, 'CloudsSpeed')) this.props.push([5, Math.round(f32(a, 'CloudsSpeed', 1) * 256)]);
        if (child(a, 'WeatherSpeed')) this.props.push([6, Math.round(f32(a, 'WeatherSpeed', 1) * 256)]);
        if (child(a, 'WeatherFade')) this.props.push([7, Math.round(f32(a, 'WeatherFade', 1) * 128)]);
        if (child(a, 'ExpFog')) this.props.push([8, num(a, 'ExpFog', 0) & 0xFF]);
        if (child(a, 'SidesOffset')) this.props.push([9, num(a, 'SidesOffset', -2)]);
        if (child(a, 'SkyboxHor')) this.props.push([10, Math.round(f32(a, 'SkyboxHor', 0) * 1024)]);
        if (child(a, 'SkyboxVer')) this.props.push([11, Math.round(f32(a, 'SkyboxVer', 0) * 1024)]);
      } else if (app) {
        this.props.push([0, num(app.v, 'SideBlock', 7) & 0xFF], [1, num(app.v, 'EdgeBlock', 8) & 0xFF], [2, num(app.v, 'SideLevel', 0)]);
      }
      var wt = child(cpe, 'EnvWeatherType');
      this.weather = wt ? num(wt.v, 'WeatherType', 0) & 0xFF : 0;
      var cd = child(cpe, 'ClickDistance');
      this.reach = cd ? num(cd.v, 'Distance', 160) & 0xFFFF : null;
    }
    World.prototype.index = function (x, y, z) { return (y * this.Z + z) * this.X + x; };
    World.prototype.has = function (id) { return id >= 0 && (id <= BUILTIN_MAX || !!this.defs[id]); };
    World.prototype.inside = function (x, y, z) { return x >= 0 && y >= 0 && z >= 0 && x < this.X && y < this.Y && z < this.Z; };
    World.prototype.file = function () { return gzip(nbtWrite(this.tree)); };   // the blocks are the tree's own array
    World.fromFile = function (bytes, name) {
      return gunzip(bytes).then(function (raw) { return new World(nbtRead(raw), name); });
    };

    // ---- the local server: ClassiCube's Classic protocol (with the extensions BT17 names) ----
    var CLIENT_SIZES = { 0x00: 131, 0x05: 9, 0x08: 10, 0x0D: 66, 0x10: 67, 0x11: 69, 0x13: 2, 0x2B: 4 };
    var EXTS = [['ClickDistance', 1], ['CustomBlocks', 1], ['BlockDefinitions', 1], ['BlockDefinitionsExt', 2],
      ['InventoryOrder', 1], ['EnvColors', 1], ['EnvMapAspect', 1], ['EnvWeatherType', 1], ['SetSpawnpoint', 1],
      ['ExtPlayerList', 2]];   // stage 2: names in white or grey over heads and in the player list, and each one's Builder
    function pkt(size) { var b = new Uint8Array(size); return { b: b, d: new DataView(b.buffer), at: 0 }; }
    function pStr(p, s) {
      s = String(s).slice(0, 64);
      for (var i = 0; i < 64; i++) p.b[p.at + i] = i < s.length ? (s.charCodeAt(i) & 0x7F) : 0x20;
      p.at += 64;
    }
    function p8(p, v) { p.b[p.at++] = v & 0xFF; }
    function p16(p, v) { p.d.setInt16(p.at, v); p.at += 2; }
    function p32(p, v) { p.d.setInt32(p.at, v); p.at += 4; }
    function readStr(u8, at) { var s = ''; for (var i = 0; i < 64; i++) s += String.fromCharCode(u8[at + i]); return s.replace(/ +$/, ''); }

    function defPacket(d) {
      var speed = Math.max(0, Math.min(255, Math.round(128 + 64 * Math.log2(d.speed > 0 ? d.speed : 1)))), p;
      var t = d.tex;   // as the world file keeps them: top, bottom, west (x min), east (x max), north (z min), south (z max)
      if (d.shape === 0) {   // a sprite (the torch): the plain definition, shape 0
        p = pkt(80); p8(p, 0x23); p8(p, d.id); pStr(p, d.name); p8(p, d.collide); p8(p, speed);
        p8(p, t[0]); p8(p, t[2]); p8(p, t[1]);
        p8(p, d.transmits); p8(p, d.sound); p8(p, d.fullBright); p8(p, 0); p8(p, d.draw);
      } else {               // anything else: the extended one (a box of any size, each side its own picture)
        var c = d.coords || [0, 0, 0, 16, d.shape, 16];
        p = pkt(88); p8(p, 0x25); p8(p, d.id); pStr(p, d.name); p8(p, d.collide); p8(p, speed);
        p8(p, t[0]); p8(p, t[2]); p8(p, t[3]); p8(p, t[4]); p8(p, t[5]); p8(p, t[1]);
        p8(p, d.transmits); p8(p, d.sound); p8(p, d.fullBright);
        for (var i = 0; i < 6; i++) p8(p, c[i]);
        p8(p, d.draw);
      }
      p8(p, d.fog[0]); p8(p, d.fog[1]); p8(p, d.fog[2]); p8(p, d.fog[3]);
      return p.b;
    }

    function Server(sock) {
      this.sock = sock; this.buf = new Uint8Array(0); this.phase = 'ident'; this.extLeft = -1;
      this.out = []; this.flushing = false; this.ready = false; this.closed = false;
      this.lastPos = null; this.posChanged = false; this.lastMoveSent = 0;
    }
    Server.prototype.write = function (u8) {
      if (this.closed) return;
      this.out.push(u8);
      if (this.flushing) return;
      this.flushing = true;
      var self = this;
      setTimeout(function () {
        self.flushing = false;
        if (self.closed || !self.out.length) return;
        var size = 0, i; for (i = 0; i < self.out.length; i++) size += self.out[i].length;
        var all = new Uint8Array(size), at = 0;
        for (i = 0; i < self.out.length; i++) { all.set(self.out[i], at); at += self.out[i].length; }
        self.out = [];
        if (self.sock.onmessage) self.sock.onmessage({ data: all.buffer });
      }, 0);
    };
    Server.prototype.feed = function (u8) {
      var b = new Uint8Array(this.buf.length + u8.length); b.set(this.buf); b.set(u8, this.buf.length);
      var at = 0;
      while (at < b.length) {
        var size = CLIENT_SIZES[b[at]];
        if (!size) { console.warn('together: the game sent packet ' + b[at]); at = b.length; break; }
        if (at + size > b.length) break;
        this.handle(b.subarray(at, at + size));
        at += size;
      }
      this.buf = b.slice(at);
    };
    Server.prototype.handle = function (p) {
      var op = p[0], d = new DataView(p.buffer, p.byteOffset, p.byteLength);
      if (op === 0x00 && this.phase === 'ident') {
        // the game's login: ClassiCube says it speaks the extensions (0x42); ours, then its list
        this.phase = 'ext';
        var info = pkt(67); p8(info, 0x10); pStr(info, 'Thunderbird Blocks'); p16(info, EXTS.length); this.write(info.b);
        for (var i = 0; i < EXTS.length; i++) {
          var e = pkt(69); p8(e, 0x11); pStr(e, EXTS[i][0]); p32(e, EXTS[i][1]); this.write(e.b);
        }
      } else if (op === 0x10 && this.phase === 'ext') {
        this.extLeft = d.getInt16(65);
        if (this.extLeft <= 0) this.levelSupport();
      } else if (op === 0x11 && this.phase === 'ext') {
        if (--this.extLeft === 0) this.levelSupport();
      } else if (op === 0x13 && this.phase === 'cbl') {
        this.phase = 'world'; this.sendWorld();
      } else if (op === 0x05 && this.ready) {
        var x = d.getUint16(1), y = d.getUint16(3), z = d.getUint16(5), mode = p[7], id = p[8];
        gameChanged(x, y, z, mode === 0 ? 0 : id);
      } else if (op === 0x08 && this.ready) {
        var pos = [d.getInt16(2), d.getInt16(4), d.getInt16(6), p[8], p[9]];
        if (!this.lastPos || pos.some(function (v, k) { return v !== this.lastPos[k]; }, this)) { this.lastPos = pos; this.posChanged = true; }
        if (spread) trySpread(pos);
      } else if (op === 0x0D && this.ready) {
        var text = cleanText(readStr(p, 2), 64).trim();
        if (text) sendSoon({ t: 'c', w: S.w, text: text });
      }
    };
    Server.prototype.levelSupport = function () {
      this.phase = 'cbl';
      this.write(Uint8Array.of(0x13, 1));
    };
    Server.prototype.sendWorld = function () {
      if (!model || me.status !== 'in') { this.waiting = true; return; }   // the world is still on its way
      this.waiting = false;
      var self = this, w = model;
      var id = pkt(131); p8(id, 0x00); p8(id, 7); pStr(id, 'Building together'); pStr(id, w.name ? 'In ' + w.name.replace(/[+-]/g, ' ') : '');   // no + or -: the game reads those as hack rules
      p8(id, 0x64);   // a builder who may place anything, as when playing alone (bedrock and water too)
      this.write(id.b);
      this.levelCopied = true; this.later = [];   // changes from here on follow the level (setBlock)
      this.sendLevel(w, null, function () {
        self.ready = true;
        self.later.forEach(function (b) { self.write(b); }); self.later = [];
        Object.keys(others).forEach(function (k) { if (others[k].pos || others[k].last) showOther(k); });
        stats.inAt = now();
        arrivedNote();
      });
    };
    // the level and everything that goes with it (stage 1's; stage 2 sends it again for a gateway trip): the block
    // definitions (those of the world before taken away), the blocks, colours, weather, this player and the spawn
    Server.prototype.sendLevel = function (w, before, done) {
      var self = this;
      if (w.reach != null) { var r = pkt(3); p8(r, 0x12); p16(r, w.reach); this.write(r.b); }
      if (before) Object.keys(before).map(Number).forEach(function (k) { if (!w.defs[k]) self.write(Uint8Array.of(0x24, k)); });
      var ids = Object.keys(w.defs).map(Number).sort(function (a, b) { return a - b; });
      ids.forEach(function (k) { self.write(defPacket(w.defs[k])); });
      // one pane in the inventory (the game places the one that suits; round 8)
      if (w.defs[67] && w.defs[67].name === 'Portal pane-NS') self.write(Uint8Array.of(0x2C, 68, 0));
      // the level: the blocks gzipped behind their count, in pieces of 1024
      var raw = new Uint8Array(4 + w.blocks.length);
      new DataView(raw.buffer).setInt32(0, w.blocks.length); raw.set(w.blocks, 4);
      var X = w.X, Y = w.Y, Z = w.Z;
      gzip(raw).then(function (gz) {
        if (self.closed) return;
        self.write(Uint8Array.of(0x02));
        for (var at = 0; at < gz.length; at += 1024) {
          var c = pkt(1028), len = Math.min(1024, gz.length - at);
          p8(c, 0x03); p16(c, len); c.b.set(gz.subarray(at, at + len), 3); c.at = 1027;
          p8(c, Math.floor(100 * (at + len) / gz.length));
          self.write(c.b);
        }
        var f = pkt(7); p8(f, 0x04); p16(f, X); p16(f, Y); p16(f, Z); self.write(f.b);
        for (var v = 0; v < 6; v++) {
          var col = w.colours[v], e = pkt(8);
          p8(e, 0x19); p8(e, v);
          if (col) { p16(e, col[0]); p16(e, col[1]); p16(e, col[2]); } else { p16(e, -1); p16(e, -1); p16(e, -1); }
          self.write(e.b);
        }
        w.props.forEach(function (pr) { var m = pkt(6); p8(m, 0x29); p8(m, pr[0]); p32(m, pr[1]); self.write(m.b); });
        self.write(Uint8Array.of(0x1F, w.weather));
        // this player: where they arrive (BT19: a newcomer a few blocks from the owner, facing them), with their name and
        // Builder; then the world's own spawn (where R takes them back to)
        var s = w.spawn, sx = s.x * 32 + 16, sy = s.y * 32 + 51, sz = s.z * 32 + 16;
        var at2 = arrivalFor(w) || { x: sx, y: sy, z: sz, yaw: s.yaw, pitch: s.pitch };
        me.arrivedAt = at2;
        self.write(entityPacket(255, (mySigned() ? '&f' : '&7') + myName(), myBuilder || 1, [at2.x, at2.y, at2.z, at2.yaw, at2.pitch]));
        self.write(listPacket(255, myName(), (mySigned() ? '&f' : '&7') + myName()));
        var sp = pkt(9); p8(sp, 0x2E); p16(sp, sx); p16(sp, sy); p16(sp, sz); p8(sp, s.yaw); p8(sp, s.pitch); self.write(sp.b);
        done();
      });
    };
    Server.prototype.setBlock = function (x, y, z, id) {
      if (!this.levelCopied) return;   // the level, when it's sent, already holds it
      var p = pkt(8); p8(p, 0x06); p16(p, x); p16(p, y); p16(p, z); p8(p, id);
      if (this.ready) this.write(p.b); else this.later.push(p.b);
    };
    Server.prototype.chat = function (text, system) {   // system: a yellow line (stage 2 writes notes with note() instead)
      // ClassiCube shows a line of up to 64 characters; longer lines go on in a second and third
      var lines = [text.slice(0, 64)];
      for (var rest = text.slice(64); rest; rest = rest.slice(62)) lines.push('> ' + rest.slice(0, 62));
      for (var i = 0; i < lines.length; i++) {
        var p = pkt(66); p8(p, 0x0D); p8(p, system ? 0xFF : 0); pStr(p, lines[i]);
        this.write(p.b);
      }
    };
    Server.prototype.close = function () { this.closed = true; };   // the game has already closed its side

    // the game's connection to this page's server (Module.tileNet, section 2)
    function openLocal() {
      var s = new FakeSocket();
      s.send = function (data) {
        if (s.readyState !== OPEN || !server || server.sock !== s) return;
        server.feed(new Uint8Array(copyBytes(data)));
      };
      s.close = function () { if (s.readyState === CLOSED) return; s.readyState = CLOSED; if (server && server.sock === s) server.closed = true; };
      server = new Server(s);
      setTimeout(function () { if (s.readyState === CONNECTING) { s.readyState = OPEN; if (s.onopen) s.onopen({}); } }, 0);
      return s;
    }

    // ---- other players in this copy's game ----
    var others = {};   // room id -> { eid, name, prev, last, prevAt, lastAt, shown }
    var eids = {};
    function eidFor(id) {
      if (others[id]) return others[id].eid;
      for (var e = 0; e < 254; e++) if (!eids[e]) { eids[e] = id; return e; }
      return -1;
    }
    function addOther(id, name) {
      if (id === live.you || others[id]) { if (others[id]) others[id].name = name; return; }
      var e = eidFor(id);
      if (e < 0) return;
      others[id] = { eid: e, name: name, prev: null, last: null, prevAt: 0, lastAt: 0, shown: null, inGame: false };
    }
    // ExtPlayerList (stage 2): a player with a name (colour codes kept: white or grey) and a skin; the skin's name is
    // one of ours ("tbuilder-3"), which the game asks for as a download and this page answers from the tile's own
    // files (tileHttp, section 1). In the protocol's units.
    function entityPacket(eid, name, builder, p) {
      var q = pkt(138); p8(q, 0x21); p8(q, eid); pStr(q, name); pStr(q, 'tbuilder-' + (cleanBuilder(builder) || 1));
      p16(q, p[0]); p16(q, p[1]); p16(q, p[2]); p8(q, p[3]); p8(q, p[4]);
      return q.b;
    }
    function listPacket(eid, plain, listed) {   // the player list (Tab): grouped under "Building together"
      var q = pkt(196); p8(q, 0x16); p16(q, eid); pStr(q, plain); pStr(q, listed); pStr(q, 'Building together'); p8(q, 0);
      return q.b;
    }
    function showOther(id) {
      var o = others[id];
      if (!o || !server || !server.ready || !o.last) return;
      server.write(entityPacket(o.eid, shown(id), S ? S.builder[id] : 1, o.last));
      server.write(listPacket(o.eid, plainName(id), shown(id)));
      o.inGame = true; o.shown = o.last.slice();
    }
    function hideOther(id) {   // out of this copy's game, kept in the list (a trip: shown again once they move)
      var o = others[id];
      if (!o) return;
      if (o.inGame && server && server.ready) { server.write(Uint8Array.of(0x0C, o.eid)); server.write(Uint8Array.of(0x18, 0, o.eid)); }
      o.inGame = false; o.last = o.prev = o.shown = null;
    }
    function removeOther(id) {
      var o = others[id];
      if (!o) return;
      if (o.inGame && server && server.ready) { server.write(Uint8Array.of(0x0C, o.eid)); server.write(Uint8Array.of(0x18, 0, o.eid)); }
      delete eids[o.eid]; delete others[id];
    }

    // ---- arriving a little apart (BT19, owner, Dec 9): about four blocks from the session's owner, facing them ----
    // In front of the owner first (where they look), then round them in steps of 45 degrees, never where someone in the
    // session already stands (so a third and fourth don't land inside each other); a spot needs solid ground
    // within two blocks up or down and room for the body (two blocks of air, no water or lava); none: the session's
    // spawn, as in stage 1. Directions as the game's own (Vec3_GetDirVector): yaw 0 faces north (z falling), 90 east.
    var LIQUID = { 8: 1, 9: 1, 10: 1, 11: 1 }, WALK_THROUGH = { 0: 1, 6: 1, 37: 1, 38: 1, 39: 1, 40: 1, 51: 1, 53: 1, 54: 1 };
    function kindOf(w, id) {   // 'solid', 'liquid' or 'air' (anything the body passes through)
      var d = w.defs[id];   // a block the world defines (our torch and panes too): by how it collides
      if (d) {
        var c = d.collide;
        return c === 2 || c === 3 || c === 4 ? 'solid' : c === 1 || c === 5 || c === 6 ? 'liquid' : 'air';
      }
      return LIQUID[id] ? 'liquid' : WALK_THROUGH[id] ? 'air' : 'solid';
    }
    function kindAt(w, x, y, z) {
      if (x < 0 || z < 0 || x >= w.X || z >= w.Z) return 'out';
      if (y < 0) return 'solid';
      if (y >= w.Y) return 'air';
      return kindOf(w, w.blocks[w.index(x, y, z)]);
    }
    function yawToward(fx, fz, tx, tz) {
      var deg = Math.atan2(tx - fx, -(tz - fz)) * 180 / Math.PI;
      return Math.round((((deg % 360) + 360) % 360) * 256 / 360) & 255;
    }
    function apartFrom(w, t, taken) {   // t: [x, y, z, yaw, pitch] in the protocol's units (y at the eyes: feet + 51)
      var tx = t[0] / 32, tz = t[2] / 32, feet = Math.floor((t[1] - 51) / 32 + 0.01), face = t[3] * 360 / 256;
      var turns = [0, 45, -45, 90, -90, 135, -135, 180];
      for (var i = 0; i < turns.length; i++) {
        var a = (face + turns[i]) * Math.PI / 180;
        var cx = Math.floor(tx + Math.sin(a) * ARRIVE_APART), cz = Math.floor(tz - Math.cos(a) * ARRIVE_APART);
        if (Math.hypot(cx + 0.5 - tx, cz + 0.5 - tz) < ARRIVE_APART - 0.75) continue;
        if ((taken || []).some(function (q) { return Math.hypot(cx + 0.5 - q[0] / 32, cz + 0.5 - q[2] / 32) < 1.5; })) continue;
        var steps = [0, 1, -1, 2, -2];
        for (var k = 0; k < steps.length; k++) {
          var fy = feet + steps[k];
          if (kindAt(w, cx, fy - 1, cz) !== 'solid' || kindAt(w, cx, fy, cz) !== 'air' || kindAt(w, cx, fy + 1, cz) !== 'air') continue;
          return { x: cx * 32 + 16, y: fy * 32 + 51, z: cz * 32 + 16, yaw: yawToward(cx + 0.5, cz + 0.5, tx, tz), pitch: 0 };
        }
      }
      return null;
    }
    // where this copy's player arrives in a world just sent: the starter where they stood (the spawn the game wrote), a
    // newcomer apart from the owner, a gateway trip at the spawn (the game then puts them at the gateway)
    function arrivalFor(w) {
      if (me.arrival !== 'apart' || !S) return null;
      var o = ownerId(), t = o && o !== live.you ? S.pos[o] : null;
      if (!t) memberIds().some(function (id) { if (id !== live.you && S.pos[id]) { t = S.pos[id]; return true; } return false; });
      if (!t) return null;
      // (the 200 ms race seen in the checks since stage 2: someone who joined just before may not have said where they
      // stand yet, so their spot is worked out as their copy worked it out, in the order they joined; Thunderbird
      // Blocks version 9)
      var taken = [];
      memberIds().forEach(function (id) {
        if (id === live.you) return;
        if (S.pos[id]) { taken.push(S.pos[id]); return; }
        var guess = apartFrom(w, t, taken);
        if (guess) taken.push([guess.x, guess.y, guess.z]);
      });
      return apartFrom(w, t, taken);
    }
    function arrivedNote() {
      if (!S) return;
      if (me.arrival === 'apart' && S.starter === live.you) note('You came back to ' + S.name + ' and lead the session again');
      else if (me.arrival === 'apart') note('You joined ' + plainName(S.starter) + ' in ' + S.name);
      else if (me.arrival === 'start') note('You started building together in ' + S.name + '. Others in the room can join you.');
      me.arrival = null;
      statusShown = null;
    }
    // where another player is drawn: between their last two positions, about one update behind (Pong's P18); the game
    // smooths between these steps itself
    function drawOthers() {
      if (!server || !server.ready) return;
      var t = now();
      Object.keys(others).forEach(function (id) {
        var o = others[id];
        if (!o.last) return;
        if (!o.inGame) { showOther(id); return; }
        var p = o.last;
        if (o.prev) {
          var gap = Math.max(100, Math.min(400, o.lastAt - o.prevAt)), k = Math.max(0, Math.min(1, (t - o.lastAt) / gap));
          p = [0, 1, 2].map(function (i) { return Math.round(o.prev[i] + (o.last[i] - o.prev[i]) * k); });
          var dy = ((o.last[3] - o.prev[3] + 384) % 256) - 128;
          p.push((Math.round(o.prev[3] + dy * k) + 256) % 256, Math.round(o.prev[4] + (((o.last[4] - o.prev[4] + 384) % 256) - 128) * k + 256) % 256);
        }
        if (o.shown && p.every(function (v, i) { return v === o.shown[i]; })) return;
        var q = pkt(10); p8(q, 0x08); p8(q, o.eid); p16(q, p[0]); p16(q, p[1]); p16(q, p[2]); p8(q, p[3]); p8(q, p[4]);
        server.write(q.b); o.shown = p;
      });
    }

    // ---- block changes: this copy's own, waiting to come back in the order ----
    var batch = {};        // index -> id: changes made since the last block message (the last one at a place wins)
    var pending = {};      // index -> { id, k }: own changes the game shows that haven't come back in the order yet
    var outstanding = [];  // own block messages not yet back: { c, ks, at }
    var ownK = 0, ownQ = 0;
    function gameChanged(x, y, z, id) {
      if (!model || !model.inside(x, y, z) || !model.has(id)) return;
      var i = model.index(x, y, z);
      batch[i] = id;
      pending[i] = { id: id, k: ++ownK };
    }
    function flushBlocks() {
      var keys = Object.keys(batch);
      if (!keys.length || !S || me.status !== 'in') return;
      if (tokensNow() < 1) return;
      var c = [], ks = {}, sent = 0;
      for (var j = 0; j < keys.length && sent < MAX_CHANGES; j++, sent++) {
        var i = +keys[j], id = batch[i];
        var x = i % model.X, z = Math.floor(i / model.X) % model.Z, y = Math.floor(i / (model.X * model.Z));
        c.push(x, y, z, id); ks[i] = pending[i] ? pending[i].k : 0;
        delete batch[i];
      }
      var data = { t: 'b', w: S.w, q: ++ownQ, c: c };   // q: this copy's own count, to know its message when it comes back
      if (send(data)) outstanding.push({ data: data, ks: ks, at: now() });
      else { ownQ--; for (var key in ks) batch[key] = pending[key] ? pending[key].id : batch[key]; }
    }
    function resendLost() {
      var t = now();
      if (outstanding.length && t - outstanding[0].at > RESEND_MS && tokensNow() >= 1) {
        var o = outstanding[0];
        if (send(o.data)) o.at = t;
      }
    }
    // a block message in the order, applied by every copy in the session the same way
    function applyBlocks(from, c, q) {
      if (!Array.isArray(c) || c.length % 4 || c.length > MAX_CHANGES * 4) return;
      var mine = from === live.you, ks = null;
      if (mine) for (var o = 0; o < outstanding.length; o++) if (outstanding[o].data.q === q) { var back = outstanding.splice(o, 1)[0]; ks = back.ks; stats.rtt.push(Math.round(now() - back.at)); if (stats.rtt.length > 50) stats.rtt.shift(); break; }
      for (var j = 0; j < c.length; j += 4) {
        var x = c[j], y = c[j + 1], z = c[j + 2], id = c[j + 3];
        if (!isInt(x) || !isInt(y) || !isInt(z) || !isInt(id) || !model.inside(x, y, z) || !model.has(id)) continue;
        var i = model.index(x, y, z);
        model.blocks[i] = id;
        var p = pending[i];
        if (p) {
          // the game shows this copy's own change, still on its way: it comes later in the order and wins, so nothing
          // to show now; when it's this very change coming back, it's settled
          if (mine && ks && ks[i] === p.k) delete pending[i];
          continue;
        }
        if (server) server.setBlock(x, y, z, id);   // the order's answer (the game may show it already)
      }
    }

    // ---- the order ----
    function sessionAlive() {
      if (!S) return false;
      for (var id in S.members) if (live.here.indexOf(id) >= 0) return true;
      return false;
    }
    function hereMessage() {
      var names = {}, signed = {}, b = {};
      Object.keys(S.members).forEach(function (id) { names[id] = S.names[id] || DEFAULT_NAME; signed[id] = !!S.signed[id]; b[id] = S.builder[id] || 1; });
      var m = { t: 'here', w: S.w, name: S.name, starter: S.starter, names: names, signed: signed, b: b, order: memberIds() };
      if (S.uri) m.uri = S.uri;
      if (S.recipe) m.recipe = S.recipe;
      return m;
    }
    function onPresence(joined) { someoneCame(joined); checkLead(); }
    function someoneCame(joined) {
      if (!S) return;
      // someone new in the room (or back after a reload): the copies in the session say what's going on, since the room
      // keeps nothing; the newcomer takes the first such line in the order
      if (me.status === 'in' && joined.some(function (id) { return id !== live.you && !S.members[id]; })) sendSoon(hereMessage());
      Object.keys(S.members).forEach(function (id) {
        if (live.here.indexOf(id) < 0) memberGone(id);
      });
      if (!Object.keys(S.members).length) { S = null; statusShown = null; }
    }
    // ---- a yellow line when the session's lead changes (MT7; the leader rule: the starter while in the session, else
    // whoever has been in it longest). Each copy in the session works it out from the same order, so no message travels:
    // "Ada leads the session now" when the starter leaves, "colorado leads the session again" when they come back.
    var leadId = null;     // who led when this copy last looked, while it's in the session
    function checkLead() {
      var o = S && me.status === 'in' ? ownerId() : null;
      if (!o) { leadId = null; return; }
      if (leadId && o !== leadId) {
        var again = o === S.starter;
        if (o === live.you) note(again ? 'You lead the session again' : 'You lead the session now');
        else note(plainName(o) + (again ? ' leads the session again' : ' leads the session now'));
      }
      leadId = o;
    }
    function memberGone(id, removed) {
      if (!S || !S.members[id]) return;
      delete S.members[id];
      removeOther(id);
      if (me.status === 'in' && id !== live.you) note(plainName(id) + (removed ? ' was removed from this session' : ' left'));
    }

    var buffered = [];     // a newcomer's events while the world is on its way (and everyone's during a trip)
    function onMessage(n, from, data) { onEvent(n, from, data); checkLead(); }
    function onEvent(n, from, data) {
      if (!data || typeof data.t !== 'string' || !isInt(n) || typeof from !== 'string') return;
      var t = data.t;
      if (t === 'start') {
        if (S && sessionAlive()) {
          if (from === live.you && me.status === 'starting') { me.status = 'alone'; join(); }   // someone else's came first
          return;
        }
        S = newSession(n, from, data.name, data.uri, data.recipe);
        addMember(from, data.who, data.signed, data.b);
        statusShown = null;
        if (from === live.you && me.status === 'starting') beginAsStarter();
        else if (from !== live.you) { askAccess(S.uri); note(plainName(from) + ' started building together in ' + sessionTitle()); }
        return;
      }
      if (t === 'here') {   // a session that started before this copy arrived (see onPresence)
        if ((S && sessionAlive()) || !isInt(data.w) || !data.names || typeof data.names !== 'object') return;
        var ids = Object.keys(data.names).slice(0, 16);
        S = newSession(data.w, typeof data.starter === 'string' ? data.starter : from, data.name, data.uri, data.recipe);
        var order = Array.isArray(data.order) ? data.order.filter(function (id) { return ids.indexOf(id) >= 0; }) : [];
        order.concat(ids).forEach(function (id) {
          if (S.members[id]) return;
          addMember(id, data.names[id], data.signed && data.signed[id], data.b && data.b[id]);
        });
        if (!S.members[from]) addMember(from, DEFAULT_NAME, false, 1);
        if (!sessionAlive()) { S = null; return; }
        statusShown = null;
        askAccess(S.uri);
        note(plainName(S.starter) + ' is building in ' + sessionTitle());
        return;
      }
      if (!S || data.w !== S.w) return;
      if (S.removed[from]) return;   // BT9: nothing from someone the owner removed, in any copy
      if (t === 'join') {
        if (!S.members[from] && memberCount() >= MAX_BUILDING) {   // BT8: full; every copy ignores it alike
          if (from === live.you && me.status === 'joining') { me.status = 'alone'; buffered = []; note('This session is full (' + MAX_BUILDING + ' building)'); }
          return;
        }
        var fresh = !S.members[from];
        addMember(from, data.who, data.signed, data.b); delete S.offers[from];
        if (from === live.you) {
          if (me.status === 'joining') { me.joinN = n; me.upto = null; me.sender = null; me.pieces = null; me.progressAt = now(); buffered = []; }
          return;
        }
        if (me.status === 'in') {
          addOther(from, S.names[from]); sendSoon({ t: 'offer', w: S.w, for: from });
          if (server) server.posChanged = true;   // so the newcomer sees this copy's player standing still too
          if (fresh) note(plainName(from) + ' joined');
        }
        return;
      }
      if (t === 'leave') { memberGone(from); return; }
      if (t === 'remove') {   // BT9: only the session's owner, only someone in it, never themselves
        var who2 = typeof data.who === 'string' ? data.who : null;
        if (from !== ownerId() || !who2 || who2 === from || !S.members[who2]) return;
        S.removed[who2] = true;
        if (who2 === live.you) {
          if (me.status !== 'alone') { backAlone(model); note('You were removed from this session'); }
          delete S.members[who2];
          return;
        }
        memberGone(who2, true);
        return;
      }
      if (t === 'offer') {
        var who = typeof data.for === 'string' ? data.for : null;
        if (!who || S.offers[who] || !S.members[from]) return;
        S.offers[who] = { from: from, upto: n };   // the first offer in the order sends
        if (from === live.you && me.status === 'in') startSnapshot(who, n);
        if (who === live.you && me.status === 'joining') { me.sender = from; me.upto = n; me.pieces = {}; me.progressAt = now(); }
        return;
      }
      if (t === 'snap') {
        if (data.for !== live.you || me.status !== 'joining' || from !== me.sender || data.upto !== me.upto) return;
        gotPiece(data);
        return;
      }
      if (!S.members[from]) return;
      if (t === 'm' && Array.isArray(data.p) && data.p.length === 5 && data.p.every(isInt)) S.pos[from] = data.p.slice();   // BT19
      if (t === 'look') {
        var b = cleanBuilder(data.b);
        if (!b) return;
        S.builder[from] = b;
        if (from !== live.you && others[from] && others[from].inGame) showOther(from);
        return;
      }
      if (t === 'trip' || t === 'go') { if (from === ownerId()) onTrip(n, from, data); return; }
      if (t === 'saved') { onSaved(from, data); return; }
      if (t !== 'b' && t !== 'm' && t !== 'c') return;
      if (me.status === 'joining' || me.status === 'loading') { buffered.push({ n: n, from: from, data: data }); return; }
      if (me.status !== 'in') return;
      apply(n, from, data);
    }
    function apply(n, from, data) {
      if (data.t === 'b') applyBlocks(from, data.c, data.q);
      else if (data.t === 'm') {
        if (from === live.you || !Array.isArray(data.p) || data.p.length !== 5 || !data.p.every(isInt)) return;
        addOther(from, S.names[from] || 'Builder');
        var o = others[from], p = data.p.map(function (v, i) { return i < 3 ? Math.max(-32768, Math.min(32767, v)) : ((v % 256) + 256) % 256; });
        o.prev = o.last; o.prevAt = o.lastAt; o.last = p; o.lastAt = now();
      } else if (data.t === 'c') {
        var text = cleanText(data.text, CHAT_MAX);
        if (text && server && server.ready) server.chat(shown(from) + '&f: ' + text, false);
      }
    }

    // ---- starting, joining, leaving ----
    function start() {
      if (live.mode !== 'room' || me.status !== 'alone' || !running) return false;
      if (S && sessionAlive()) return join();
      me.status = 'starting';
      if (!myBuilder) myBuilder = 1;
      var m = { t: 'start', name: cleanText(worldNameNow(), 64), size: worldSize(), who: myName(), signed: mySigned(), b: myBuilder };
      if (worldUri) m.uri = worldUri;
      var rh = pageHook('recipe'), r = rh ? cleanRecipe(rh()) : null;
      if (r) m.recipe = r;
      sendSoon(m);
      return true;
    }
    function worldNameNow() { return lastWorldName === 'soria-moria' ? 'Soria Moria' : (lastWorldName || 'A world'); }
    function beginAsStarter() {
      // the world as the game has it now becomes the session's; the game then connects to this page's server
      var bytes = null;
      try { if (withCString(SAVE_PATH, function (c) { return _Tile_TogetherWriteWorld(c); }) === 0) bytes = window.CCFS.readFile(SAVE_PATH); } catch (e) { console.warn(e); }
      if (!bytes) { me.status = 'alone'; sendSoon({ t: 'leave', w: S.w }); return; }
      me.status = 'loading'; me.arrival = 'start'; buffered = [];
      enterGame();
      World.fromFile(bytes, S.name).then(function (w) { model = w; settle(); }, function (e) {
        console.warn('together: ' + e); leave();
      });
    }
    function join() {
      if (live.mode !== 'room' || me.status !== 'alone' || !running || !S || !sessionAlive()) return false;
      if (S.removed[live.you] || memberCount() >= MAX_BUILDING) return false;
      if (!canSee()) { askAccess(S.uri, true); return false; }   // S3-1: a private world only for people let in
      if (!myBuilder) myBuilder = nextFree();
      me.status = 'joining'; me.tries = 0; me.joinAsked = now(); me.arrival = 'apart'; stats.joins++;
      sendSoon({ t: 'join', w: S.w, who: myName(), signed: mySigned(), b: myBuilder });
      return true;
    }
    function gotPiece(m) {
      if (!isInt(m.i) || !isInt(m.of) || m.i < 0 || m.i >= m.of || m.of > 4096 || typeof m.bytes !== 'string') return;
      if (me.pieces[m.i]) return;
      me.pieces[m.i] = m.bytes; me.len = m.len; me.sha = m.sha; me.of = m.of; me.progressAt = now(); stats.piecesGot++;
      if (Object.keys(me.pieces).length < m.of) return;
      var parts = [], size = 0;
      for (var i = 0; i < m.of; i++) { var u = unb64(me.pieces[i]); parts.push(u); size += u.length; }
      var all = new Uint8Array(size), at = 0;
      parts.forEach(function (u) { all.set(u, at); at += u.length; });
      if (size !== me.len || sha256(all) !== me.sha) {
        me.badChecks = (me.badChecks || 0) + 1;
        if (me.badChecks > 1) { giveUp('the world didn\'t arrive whole'); return; }
        askAgain(); return;
      }
      me.status = 'loading';
      enterGame();
      World.fromFile(all, S.name).then(function (w) {
        model = w;
        buffered = buffered.filter(function (e) { return e.n > me.upto; });
        settle();
      }, function (e) { giveUp(String(e)); });
    }
    // the world is in: apply what came meanwhile, in order, then carry on with the order as it comes
    function settle() {
      if (!S) { leave(); return; }
      var list = buffered; buffered = [];
      me.status = 'in';
      leadId = null; checkLead();   // who leads as this copy comes in, taken quietly
      Object.keys(S.members).forEach(function (id) { if (id !== live.you) addOther(id, S.names[id]); });
      list.forEach(function (e) { if (S.members[e.from] || e.data.t === 'b') apply(e.n, e.from, e.data); });
      if (me.joinAsked) { stats.joinMs = Math.round(now() - me.joinAsked); me.joinAsked = 0; }
      if (server && server.waiting) server.sendWorld();
      statusShown = null;
    }
    function enterGame() {
      var eh = pageHook('entering');
      if (eh) { try { eh(); } catch (e) { console.warn(e); } }
      nameGame();
      try { withCString(LOCAL_HOST, function (c) { _Tile_TogetherJoin(c, LOCAL_PORT); }); } catch (e) { console.warn(e); }
    }
    // the session's world named in the game (stage 4 finding: a level from a server leaves the game's world nameless, so
    // Save level's box came up blank): the file name a save in the session gets (saveWorld's), '' when leaving
    function nameGame() {
      var base = S ? safeWorldPath(S.name).slice(5).replace(/\.cw$/i, '') : '';
      try { withCString(base, function (c) { _Tile_TogetherSetName(c); }); } catch (e) { console.warn(e); }
    }
    function askAgain() {
      if (++me.tries > TRIES) { giveUp('nobody sent the world'); return; }
      me.joinN = null; me.upto = null; me.sender = null; me.pieces = null; me.progressAt = now(); buffered = [];
      me.status = 'joining';
      sendSoon({ t: 'join', w: S.w, who: myName(), signed: mySigned(), b: myBuilder || 1 });
    }
    function giveUp(why) {
      console.warn('together: could not join (' + why + ')');
      if (S) sendSoon({ t: 'leave', w: S.w });
      backAlone(null);
      note('Couldn\'t join the session: ' + why + '.');
    }
    function leave() {
      if (me.status === 'alone') return false;
      if (S) sendSoon({ t: 'leave', w: S.w });
      backAlone(model);
      return true;
    }
    // back to playing alone, in the session's world as it stands (or the game's own start if there is none)
    function backAlone(w) {
      var wasInGame = me.status === 'in' || me.status === 'loading';
      var keptRecipe = S && S.recipe && w ? S.recipe : null;
      me = { status: 'alone' };
      statusShown = null; pendingArrive = null;
      Object.keys(others).forEach(removeOther);
      batch = {}; pending = {}; outstanding = []; buffered = []; snaps = []; model = null;
      if (!wasInGame) { if (server) { server.close(); server = null; } return; }
      try { withCString('', function (c) { _Tile_TogetherSetName(c); }); } catch (e) { }
      try { _Tile_TogetherLeave(); } catch (e) { console.warn(e); }
      if (server) { server.close(); server = null; }
      var lh = pageHook('left');
      if (lh) { try { lh(keptRecipe); } catch (e) { console.warn(e); } }
      var name = safeWorldPath((w && w.name) || lastWorldName || 'Building together');
      (w ? w.file() : Promise.resolve(fallbackWorld)).then(function (bytes) {
        if (!bytes) return;
        window.CCFS.writeFile(name, new Uint8Array(bytes));
        withCString(name, function (p) { _Tile_LoadWorld(p); });
      });
    }

    // ---- sending the world to a newcomer: the first offer's copy, frozen at its offer, in pieces ----
    var snaps = [];
    function startSnapshot(who, upto) {
      model.file().then(function (bytes) {
        var sha = sha256(bytes), of = Math.max(1, Math.ceil(bytes.length / PIECE));
        snaps.push({ who: who, upto: upto, bytes: bytes, sha: sha, of: of, next: 0, w: S.w });
        stats.snapSent.push({ who: who, bytes: bytes.length, of: of });
      });
    }
    var lastSnapAt = 0;
    function sendPiece() {
      if (!snaps.length || !S || now() - lastSnapAt < SNAP_MS) return;
      var s = snaps[0];
      if (!S.members[s.who] || s.w !== S.w) { snaps.shift(); return; }
      var i = s.next, part = s.bytes.subarray(i * PIECE, (i + 1) * PIECE);
      if (!send({ t: 'snap', w: s.w, for: s.who, upto: s.upto, i: i, of: s.of, len: s.bytes.length, sha: s.sha, bytes: b64(part) }, KEEP_SNAP)) return;
      lastSnapAt = now(); stats.piecesSent++;
      if (++s.next >= s.of) snaps.shift();
    }

    // ---- the gateway trip (BT10): the owner's Save and go first (the host's), then everyone's 5 seconds, then everyone ----
    // goes, each copy fetching the world through its own host and arriving through the gateway
    var pendingArrive = null;   // the gateway to arrive through once the trip's world has opened in the game
    var tripTimer = null;
    function ownerEntered(g) {   // the game says this player walked into a gateway's panes, in a session
      if (me.status !== 'in' || !S) return;
      if (live.you !== ownerId()) {
        var now2 = now();
        if (!me.closedNoteAt || now2 - me.closedNoteAt > 3000) note('Only ' + plainName(ownerId()) + ' can take the session through a gateway.');
        me.closedNoteAt = now2;
        return;
      }
      if (S.trip) return;   // a trip already on its way
      if (!(welcome && welcome.host === 'raku')) {
        if (!noHostNoted) { noHostNoted = true; note(NOTE_NO_HOST); }
        return;
      }
      var m = { box: g.box, axis: g.axis, at: g.at, facing: compass(g.yaw), yaw: Math.round(g.yaw), changed: g.changed, session: true };
      if (S.uri) m.uri = S.uri;
      post('gateway-entered', m);
    }
    function sessionTrip(m) {    // the host's answer: where the session goes
      if (me.status !== 'in' || !S || live.you !== ownerId() || S.trip || typeof m.uri !== 'string') return;
      var d = { t: 'trip', w: S.w, to: cleanText(m.name || 'another world', 64), uri: m.uri.slice(0, 512) };
      if (m.arrive && cleanBox(m.arrive.box)) d.arrive = { box: cleanBox(m.arrive.box), axis: m.arrive.axis === 'ns' || m.arrive.axis === 'we' ? m.arrive.axis : undefined };
      sendSoon(d);
    }
    function announce(text, small) {
      try { withCString(text, function (c) { _Tile_TogetherMessage(100, c); }); } catch (e) { }
      try { withCString(small || '', function (c) { _Tile_TogetherMessage(102, c); }); } catch (e) { }
    }
    function onTrip(n, from, data) {
      if (data.t === 'trip') {
        if (S.trip || typeof data.uri !== 'string') return;
        S.trip = { to: cleanText(data.to, 64), uri: data.uri.slice(0, 512), arrive: data.arrive || null, n: n, at: now() };
        if (me.status === 'in') {
          // S3-7: into a private world, its name only for people let in (asked of this copy's host as the warning starts)
          var trip = S.trip;
          if (isPrivateUri(trip.uri)) askAccess(trip.uri);
          var lineNow = function () { return plainName(from) + ' is taking everyone to ' + (accessOf(trip.uri) === 'yes' ? trip.to : PRIVATE_NAME); };
          note(lineNow() + ' in ' + TRIP_S + ' s');
          var left = TRIP_S;
          var tick = function () {
            if (!S || S.trip !== trip) { announce('', ''); return; }
            if (left <= 0) {
              announce('', '');
              if (live.you === ownerId() && me.status === 'in') sendSoon({ t: 'go', w: S.w, uri: trip.uri, name: trip.to, arrive: trip.arrive || undefined });
              return;
            }
            announce('&e' + lineNow() + ' in ' + left + ' s', from === live.you ? '' : '&7' + (lastPointer === 'touch' ? '... > Main menu > Save level' : 'Esc > Save level') + ' to keep a copy');
            left--; tripTimer = setTimeout(tick, 1000);
          };
          if (tripTimer) clearTimeout(tripTimer);
          tick();
        }
        return;
      }
      // go: the session's world number becomes this message's; everyone in it fetches the world and arrives
      if (!S.trip || data.uri !== S.trip.uri) return;
      var arrive = S.trip.arrive, name = S.trip.to;
      S.w = n; S.name = name; S.uri = data.uri; S.trip = null; S.offers = {}; snaps = []; S.recipe = null;
      if (me.status === 'in') nameGame();
      statusShown = null;
      if (me.status === 'joining') { giveUp('the session went to another world'); return; }
      if (me.status !== 'in') return;
      me.status = 'loading'; me.trip = { uri: data.uri, n: n, asked: now() }; buffered = [];
      batch = {}; pending = {}; outstanding = [];
      Object.keys(others).forEach(hideOther);
      post('world-fetch', { uri: data.uri });
      me.trip.timer = setTimeout(function () { tripFailed(data.uri); }, FETCH_MS);
      me.trip.arrive = arrive;
    }
    function tripFailed(uri, reason) {
      if (!me.trip || me.trip.uri !== uri) return;
      clearTimeout(me.trip.timer);
      var name = S ? S.name : 'the next world';
      leave();
      // S3-7: a private destination this person wasn't added to (their host says so)
      if (reason === 'private') note('The session went into a private world you weren\'t added to. You\'re building alone here now.');
      else note('Couldn\'t follow the session to ' + name + '.');
    }
    function worldFetched(m) {
      if (!me.trip || !m || m.uri !== me.trip.uri || !S) return;
      var trip = me.trip;
      clearTimeout(trip.timer);
      World.fromFile(new Uint8Array(copyBytes(m.bytes)), S.name).then(function (w) {
        if (me.trip !== trip) return;
        var before = model ? model.defs : null;
        model = w; me.trip = null; me.arrival = 'trip';
        lastWorldName = S.name; worldUri = S.uri;
        pendingArrive = trip.arrive ? { box: trip.arrive.box, axis: trip.arrive.axis, note: m.note } : { note: m.note };
        var list = buffered; buffered = [];
        me.status = 'in';
        if (server && server.ready) {
          server.ready = false; server.later = [];
          server.sendLevel(w, before, function () {
            server.ready = true;
            server.later.forEach(function (b) { server.write(b); }); server.later = [];
            list.forEach(function (e) { if (S && S.members[e.from]) apply(e.n, e.from, e.data); });
            server.posChanged = true;
          });
        }
      }, function () { tripFailed(trip.uri); });
    }
    // the trip's world has opened in the game (its gateways listed): put the player at the gateway, show the host's note
    function worldOpenedInGame() {
      if (!pendingArrive || me.status !== 'in') return;
      var a = pendingArrive; pendingArrive = null;
      if (a.box && setArrival({ box: a.box, axis: a.axis }, true)) spreadAfter(a.box, a.axis);
      if (typeof a.note === 'string' && a.note) note(a.note);
      note('Everyone arrived in ' + S.name);
    }

    // ---- spreading arrivals after a gateway trip (MT7: the owner's six spots, blocks-multiplayer-plan.md, "Later") ----
    // Stage 4's live test: every copy's game stepped its player out at the same spot, and the game's pushing left one
    // Builder half inside the gateway's glass and another through to its far side. Now the leader stays where the game
    // put them (one step out, in the middle); the others go to fixed spots on the same side, a step or two further out,
    // a block apart, facing away from the gateway, by their place in the session's order. A spot that's blocked, a drop
    // or water passes to the next free one; the leader's spot comes last. Every copy works out the same spots from the
    // same world and order, so nobody lands on anyone else; each copy moves only its own player (the protocol's
    // teleport, player 255), once the game has said where it put them.
    var SPREAD_SPOTS = [[1, 0], [2, -2], [2, 2], [3, 0], [4, -2], [4, 2], [3, -4], [3, 4], [5, 0], [5, -4], [5, 4]];
    var SPREAD_MS = 4000;  // how long to wait for the game to report the player at the gateway
    var spread = null;     // { box, axis, until } after this copy's game was told to step its player out of the gateway
    function spreadAfter(box, axis) {
      if (!box || !box.min || !box.max || !(axis === 'we' || axis === 'ns')) return;
      var b = { min: box.min.map(Math.floor), max: box.max.map(Math.floor) };
      if (b.min.concat(b.max).some(function (v) { return !isFinite(v); })) return;
      spread = { box: b, axis: axis, until: now() + SPREAD_MS };
    }
    // the spots for this gateway and side, in order: [{ x, y, z, yaw } in blocks (feet), or null where there's no room]
    function spreadSpots(w, box, axis, side) {
      var we = axis === 'we', A = we ? 0 : 2, O = we ? 2 : 0;   // along the gateway, and out of it
      var c = (box.min[A] + box.max[A] + 1) / 2, edge = side < 0 ? box.min[O] : box.max[O], y0 = box.min[1];
      var yawDeg = we ? (side < 0 ? 0 : 180) : (side < 0 ? 270 : 90);
      return SPREAD_SPOTS.map(function (sp) {
        var a = c + sp[1], oc = edge + side * sp[0];
        var lo = Math.floor(a - 0.3), hi = Math.floor(a + 0.3), steps = [0, 1, -1];
        for (var k = 0; k < steps.length; k++) {
          var fy = y0 + steps[k], ok = true;
          for (var ac = lo; ac <= hi && ok; ac++) {
            var x = we ? ac : oc, z = we ? oc : ac;
            if (x >= box.min[0] && x <= box.max[0] && z >= box.min[2] && z <= box.max[2]) ok = false;
            else ok = kindAt(w, x, fy - 1, z) === 'solid' && kindAt(w, x, fy, z) === 'air' && kindAt(w, x, fy + 1, z) === 'air';
          }
          if (ok) return { x: we ? a : oc + 0.5, y: fy, z: we ? oc + 0.5 : a, yaw: yawDeg };
        }
        return null;
      });
    }
    // which spot each person takes: the leader the first, the others theirs by order, else the next free one, the
    // leader's last (then they stay where the game put them)
    function spreadPlan(spots, ids) {
      var taken = { 0: true }, plan = {};
      ids.forEach(function (id, i) {
        if (i === 0) { plan[id] = 0; return; }
        for (var k = 0; k < spots.length; k++) {
          var j = 1 + ((i - 1 + k) % (spots.length - 1));
          if (spots[j] && !taken[j]) { taken[j] = true; plan[id] = j; return; }
        }
        plan[id] = 0;
      });
      return plan;
    }
    function trySpread(pos) {
      var sp = spread;
      if (!sp || !S || !model || me.status !== 'in') { spread = null; return; }
      if (now() > sp.until) { spread = null; return; }
      var we = sp.axis === 'we', A = we ? 0 : 2, O = we ? 2 : 0;
      var p = [pos[0] / 32, pos[1] / 32, pos[2] / 32], lo = sp.box.min, hi = sp.box.max;
      // wait until the game has put the player just outside the gateway (the trip's world is new to it)
      var out = p[O] < lo[O] ? lo[O] - p[O] : p[O] > hi[O] + 1 ? p[O] - hi[O] - 1 : 0;
      if (out <= 0 || out > 1.5 || p[A] < lo[A] - 0.5 || p[A] > hi[A] + 1.5) return;
      spread = null;
      var side = p[O] < lo[O] ? -1 : 1, owner = ownerId();
      var ids = [owner].concat(memberIds().filter(function (id) { return id !== owner; }));
      var plan = spreadPlan(spreadSpots(model, sp.box, sp.axis, side), ids), j = plan[live.you];
      me.spreadSpot = j || 0;
      if (!j) return;
      var t = spreadSpots(model, sp.box, sp.axis, side)[j];
      var q = pkt(10); p8(q, 0x08); p8(q, 255);
      p16(q, Math.round(t.x * 32)); p16(q, t.y * 32 + 51); p16(q, Math.round(t.z * 32));
      p8(q, Math.round(t.yaw * 256 / 360) & 255); p8(q, 0);
      if (server && server.ready) server.write(q.b);
    }

    // ---- "Sam saved Storybook Cove" (stage 3, BT26): a save in place of the session's own world, told to everyone ----
    // The saver's host says the record was written (world-recorded); only then does the saver's copy tell the others,
    // like a line of chat. Every copy (those not building too) writes the yellow line and tells its own host, which may
    // show a link to the world. A credited copy someone else saves stays theirs: no event.
    function worldRecorded(m) {
      if (!m || typeof m.uri !== 'string' || m.uri.length > 512) return;
      var title = cleanText(m.title, 64) || 'this world';
      if (S && me.status === 'in' && sessionAlive()) {
        if (m.inPlace === true && S.uri && m.uri === S.uri) sendSoon({ t: 'saved', w: S.w, uri: S.uri, title: title });
        // S3-6 (the session-address fix, Mandala's stage 3 finding): a session that started on a world never saved learns
        // its address when the session's owner first saves it, so its gateways work and later saves are told; a private
        // address never (a session is private from its start or never; Raku offers only Everyone there)
        else if (!S.uri && live.you === ownerId() && !isPrivateUri(m.uri)) sendSoon({ t: 'saved', w: S.w, uri: m.uri, title: title, first: true });
        return;
      }
      if (me.status === 'alone') { worldUri = m.uri; worldOwn = true; }   // the record is this copy's open world from now on
    }
    function onSaved(from, data) {
      if (typeof data.uri !== 'string' || data.uri.length > 512) return;
      if (!S.uri && data.first === true && from === ownerId() && !isPrivateUri(data.uri)) {   // S3-6: the session's address
        S.uri = data.uri;
        if (me.status === 'in') { worldUri = S.uri; if (from === live.you) worldOwn = true; }
      }
      if (data.uri !== S.uri) return;
      if (sessionPrivate() && me.status !== 'in') return;   // S3-5: people not building in a private session hear nothing
      var title = cleanText(data.title, 64) || S.name;
      note((from === live.you ? 'You' : plainName(from)) + ' saved ' + title);
      post('session-saved', { uri: S.uri, title: title, who: S.names[from] || DEFAULT_NAME, signed: !!S.signed[from] });
    }
    // the session's world saved as Save level does (maps/<name>.cw, which the game's file hook hands on as world-saved,
    // with the session's address): save-world in a session, and the checks' stand-in for the Save level screen
    function saveWorld() {
      if (me.status !== 'in' || !S) return false;
      try { return withCString(safeWorldPath(S.name), function (c) { return _Tile_TogetherWriteWorld(c); }) === 0; } catch (e) { return false; }
    }
    var stateTold = null;   // session-state as last told to the host
    function tellState() {
      var on = me.status !== 'alone';
      if (on === stateTold || !welcome) return;
      stateTold = on;
      post('session-state', { in: on });
    }
    setInterval(tellState, 250);
    // session-info (private worlds stage 3): what this copy's host needs about the session it's in, told when it changes:
    // the session's address, whether this copy started or leads it, and who's building (names as the game shows them,
    // signed in or typed), so Raku can offer the add box (S3-2), warn before a trip into a private world (S3-7) and
    // take someone out when they're removed from the world (S3-8). Out of a session: { in: false }.
    var infoTold = null;
    function tellInfo() {
      if (!welcome) return;
      var info = { in: false };
      if (me.status === 'in' && S && sessionAlive()) {
        info = { in: true, uri: S.uri || null, starter: S.starter === live.you, lead: ownerId() === live.you,
          members: memberIds().map(function (id) { return { name: S.names[id] || DEFAULT_NAME, signed: !!S.signed[id], you: id === live.you }; }) };
      }
      var key = JSON.stringify(info);
      if (key === infoTold) return;
      infoTold = key;
      post('session-info', info);
    }
    setInterval(tellInfo, 250);
    // session-remove { name } from the host (S3-8): someone was taken off the world while building; the session's owner
    // removes them (signed-in names only: only those can have been added), as their own Remove would
    function removeByName(m) {
      if (!m || typeof m.name !== 'string' || me.status !== 'in' || !S || live.you !== ownerId()) return;
      var name = cleanWho(m.name);
      memberIds().forEach(function (id) {
        if (id !== live.you && S.signed[id] && S.names[id] === name) sendSoon({ t: 'remove', w: S.w, who: id });
      });
    }

    // ---- Save and join (BT20): the host saves the open world in place, then this copy joins ----
    var saving = null;
    function saveAndJoin() {
      if (saving) return;
      saving = { at: now() };
      post('save-quietly', {});
      saving.timer = setTimeout(function () { savedQuietly({ ok: false }); }, SAVE_MS);
    }
    function savedQuietly(m) {
      if (!saving) return;
      clearTimeout(saving.timer); saving = null;
      if (m && m.ok === true) { join(); ui.screen = null; }
      else { note('Couldn\'t save the world, so you didn\'t join.'); }
    }

    // ---- the Builders (BT12): six skins shipping in the tile, one labelled file (static/builders.bin, as the sounds) ----
    var builderFiles = null, pictures = {};
    function loadBuilders() {
      if (!builderFiles) {
        builderFiles = fetchLabelled(BUILDERS_FILE).then(function (u) {
          var n = u[0] | (u[1] << 8) | (u[2] << 16) | (u[3] << 24);
          var index = JSON.parse(new TextDecoder().decode(u.subarray(4, 4 + n))), data = u.subarray(4 + n), out = {};
          Object.keys(index).forEach(function (k) { out[k] = data.slice(index[k][0], index[k][0] + index[k][1]); });
          return out;
        }).catch(function (e) { console.warn('builders: ' + e); return {}; });
        builderFiles.then(makePictures);
      }
      return builderFiles;
    }
    // the menus' pictures: each Builder's front, 16 x 32 (head, body, arms and legs from the classic skin layout)
    function makePictures(files) {
      Object.keys(files).forEach(function (k) {
        var m = /^builder-(\d)$/.exec(k);
        if (!m) return;
        var i = +m[1] - 1;
        try {
          createImageBitmap(new Blob([files[k]], { type: 'image/png' })).then(function (img) {
            var c = document.createElement('canvas'); c.width = 64; c.height = 32;
            var g = c.getContext('2d'); g.drawImage(img, 0, 0);
            var src = g.getImageData(0, 0, 64, 32).data, out = new Uint8Array(16 * 32 * 4);
            function copy(sx, sy, w, h, dx, dy, mirror) {
              for (var y = 0; y < h; y++) for (var x = 0; x < w; x++) {
                var fx = mirror ? sx + w - 1 - x : sx + x, si = ((sy + y) * 64 + fx) * 4, di = ((dy + y) * 16 + dx + x) * 4;
                out[di] = src[si]; out[di + 1] = src[si + 1]; out[di + 2] = src[si + 2]; out[di + 3] = src[si + 3];
              }
            }
            copy(8, 8, 8, 8, 4, 0); copy(20, 20, 8, 12, 4, 8); copy(44, 20, 4, 12, 0, 8); copy(44, 20, 4, 12, 12, 8, true);
            copy(4, 20, 4, 12, 4, 20); copy(4, 20, 4, 12, 8, 20, true);
            pictures[i] = out; uiVersion++;
          });
        } catch (e) { }
      });
    }
    function skinBytes(url) {   // the game's skin request for one of ours ("…/tbuilder-3.png"), else null
      var m = /\/tbuilder-([1-6])\.png(?:[?#].*)?$/i.exec(String(url));
      if (!m) return null;
      stats.skins++;
      return loadBuilders().then(function (files) {
        var b = files['builder-' + m[1]];
        return b ? { status: 200, bytes: b.slice().buffer } : { status: 404 };
      });
    }
    function pickBuilder(b) {   // the player picked a Builder (1 to 6): remembered by the host, seen by the others
      b = cleanBuilder(b);
      if (!b) return;
      var changed = b !== myBuilder;
      myBuilder = b;
      if (changed) post('builder-picked', { builder: b });
      if (S && me.status === 'in' && S.members[live.you] && changed) {
        S.builder[live.you] = b;
        sendSoon({ t: 'look', w: S.w, b: b });
        if (server && server.ready && server.lastPos) server.write(entityPacket(255, (mySigned() ? '&f' : '&7') + myName(), b, server.lastPos));
      }
    }

    // ---- the top-right status lines (BT20): someone building and you not in it, or you in the session ----
    var statusShown = null, lastPointer = 'mouse';
    window.addEventListener('pointerdown', function (e) { lastPointer = e.pointerType === 'touch' ? 'touch' : 'mouse'; }, true);
    function statusLines() {
      if (live.mode !== 'room' || !S || !sessionAlive()) return ['', ''];
      if (me.status === 'alone') {
        if (S.removed[live.you]) return ['', ''];
        var who = plainName(ownerId() || S.starter);
        if (!canSee()) return ['&e' + who + ' is building in ' + PRIVATE_NAME, ''];   // S3-3: no title, no way in
        return ['&e' + who + ' is building in ' + S.name, '&e' + (lastPointer === 'touch' ? '... > ' : 'Esc > ') + 'Join ' + who];
      }
      return ['&eBuilding together in ' + S.name, ''];
    }
    function refreshStatus(force) {
      if (!running) return;
      var lines = statusLines(), key = lines.join('\n');
      if (!force && key === statusShown) return;
      statusShown = key;
      try {
        withCString(lines[0], function (c) { _Tile_TogetherMessage(1, c); });
        withCString(lines[1], function (c) { _Tile_TogetherMessage(2, c); });
      } catch (e) { }
    }

    // ---- the screens (BT20, BT21): what the game's one screen holds, read by the game (Module.tileTogether) ----
    var ui = { screen: null, pick: 0 }, uiVersion = 1, uiKey = '';
    function ownWorldChanged() {   // 0 nothing to keep, 1 your own world changed, 2 someone else's (or none saved)
      var changed = false;
      try { changed = _Tile_Changed() !== 0; } catch (e) { }
      return !changed ? 0 : (worldOwn ? 1 : 2);
    }
    function usedBy() {   // names (coloured) under each Builder the session's people use
      var out = ['', '', '', '', '', ''];
      memberIds().forEach(function (id) {
        if (id === live.you) return;
        var i = (S.builder[id] || 1) - 1;
        out[i] = out[i] ? out[i] + ' ' + shown(id) : shown(id);
      });
      return out;
    }
    function describe() {
      var scr = ui.screen;
      if (!scr) return null;
      var alive = !!(S && sessionAlive());
      if (scr === 'start' && alive) scr = ui.screen = 'join';
      if (scr === 'join' && !alive) scr = ui.screen = 'start';
      if ((scr === 'session' || scr === 'builder') && me.status === 'alone') scr = ui.screen = alive ? 'join' : 'start';
      var d = { title: '', line: '', heading: '', builders: 0, sel: ui.pick, under: [], rows: [], buttons: [], off: [], back: 0, ids: [] };
      if (scr === 'start') {
        d.title = 'Build together in ' + worldNameNow();
        d.line = 'Others in the room can join you here.';
        d.heading = 'Your Builder'; d.builders = BUILDERS;
        d.buttons = ['Start', 'Cancel'];
      } else if (scr === 'join' && !canSee()) {
        // S3-3: a private world this person wasn't added to (or the host hasn't answered yet): Join rests
        var a = access[S.uri] || {}, by = a.by || plainName(S.starter);
        d.title = 'This world is private';
        d.line = a.state === 'no' ? 'Only people ' + by + ' added can join. Ask them to add you.' : 'Checking whether you were added...';
        d.buttons = ['Join', 'Cancel']; d.off = [1, 0];
      } else if (scr === 'join') {
        var who = plainName(S.starter), names = memberIds().map(plainName);
        d.title = 'Join ' + who + ' in ' + S.name;
        d.heading = 'Your Builder'; d.builders = BUILDERS; d.under = usedBy();
        var full = memberCount() >= MAX_BUILDING, removed = !!S.removed[live.you], changed = ownWorldChanged();
        if (removed) { d.line = 'You were removed from this session'; d.buttons = ['Join', 'Cancel']; d.off = [1, 0]; }
        else if (full) { d.line = 'This session is full (' + MAX_BUILDING + ' building)'; d.buttons = ['Join', 'Cancel']; d.off = [1, 0]; }
        else if (saving) { d.line = 'Saving ' + worldNameNow() + '...'; d.buttons = ['Cancel']; }
        else if (changed === 1) { d.line = 'You changed ' + worldNameNow() + ' since it was saved.'; d.buttons = ['Save and join', 'Join without saving', 'Cancel']; }
        else if (changed === 2) { d.line = 'Your changes to this world won\'t be kept.'; d.buttons = ['Join', 'Cancel']; }
        else { d.line = names.length + ' building: ' + names.join(', '); d.buttons = ['Join', 'Cancel']; }
      } else if (scr === 'session') {
        d.title = (me.status === 'in' ? 'Building together in ' : 'Joining ') + S.name;
        d.line = me.status === 'in' ? '' : 'Getting the world...';
        var owner = ownerId();
        memberIds().slice(0, 6).forEach(function (id) {
          d.rows.push((S.signed[id] ? '&f' : '&7') + plainName(id) + '&f' + (id === live.you ? ' (you' + (id === S.starter ? ', started it)' : ')') : (id === S.starter ? ' (started it)' : '')));
          d.ids.push({ id: id, builder: (S.builder[id] || 1) - 1, remove: owner === live.you && id !== live.you ? 1 : 0 });
        });
        d.buttons = ['Change Builder...', 'Leave session']; d.back = 1;
      } else if (scr === 'builder') {
        d.title = 'Your Builder'; d.builders = BUILDERS; d.under = usedBy(); d.buttons = ['Done'];
      }
      return d;
    }
    function uiNow() {
      var d = describe(), key = JSON.stringify(d) + (Object.keys(pictures).length);
      if (key !== uiKey) { uiKey = key; uiVersion++; }
      return d;
    }
    function act(what, arg) {
      var d = uiNow();
      if (what === 0) {   // the pause menu's (or the "..." screen's) button
        if (live.mode !== 'room') { ui.screen = null; return; }
        loadBuilders();
        ui.screen = me.status === 'alone' ? (S && sessionAlive() ? 'join' : 'start') : 'session';
        ui.pick = (myBuilder || (me.status === 'alone' ? nextFree() : 1)) - 1;
        if (ui.screen === 'join' && sessionPrivate()) askAccess(S.uri, true);   // S3-3: added meanwhile? ask again
        return;
      }
      if (what === 4) { ui.screen = null; return; }
      if (!d) return;
      if (what === 1 && d.builders && arg >= 0 && arg < BUILDERS) {
        ui.pick = arg;
        if (ui.screen === 'builder') pickBuilder(arg + 1);
        return;
      }
      if (what === 2 && d.ids[arg] && d.ids[arg].remove) { sendSoon({ t: 'remove', w: S.w, who: d.ids[arg].id }); return; }
      if (what !== 3 || !d.buttons[arg] || d.off[arg]) return;
      var b = d.buttons[arg];
      if (b === 'Cancel') { if (saving) { clearTimeout(saving.timer); saving = null; } ui.screen = null; }
      else if (b === 'Start') { pickBuilder(ui.pick + 1); ui.screen = null; start(); }
      else if (b === 'Join' || b === 'Join without saving') { pickBuilder(ui.pick + 1); ui.screen = null; join(); }
      else if (b === 'Save and join') { pickBuilder(ui.pick + 1); saveAndJoin(); }
      else if (b === 'Change Builder...') { ui.screen = 'builder'; ui.pick = (myBuilder || 1) - 1; }
      else if (b === 'Done') { ui.screen = 'session'; }
      else if (b === 'Leave session') { ui.screen = null; leave(); }
    }
    var tileTogether = {
      text: function (key, i) {
        if (key === 'label') {
          if (live.mode !== 'room') return '';
          if (me.status !== 'alone') return 'Building together...';
          return S && sessionAlive() ? 'Join ' + plainName(ownerId() || S.starter) + '...' : 'Build together...';
        }
        var d = uiNow();
        if (!d) return '';
        if (key === 'under') return d.under[i] || '';
        if (key === 'row') return d.rows[i] || '';
        if (key === 'button') return d.buttons[i] || '';
        return d[key] || '';
      },
      num: function (key, i) {
        var d = uiNow();
        if (key === 'version') return uiVersion;
        if (!d) return 0;
        if (key === 'rows') return d.rows.length;
        if (key === 'buttons') return d.buttons.length;
        if (key === 'buttonOff') return d.off[i] ? 1 : 0;
        if (key === 'rowBuilder') return d.ids[i] ? d.ids[i].builder : -1;
        if (key === 'rowRemove') return d.ids[i] ? d.ids[i].remove : 0;
        return d[key] | 0;
      },
      act: act,
      picture: function (i) { return pictures[i] || null; }
    };
    // ---- the clock: what goes out, and when ----
    var lastBlocksAt = 0, lastMoveAt = 0;
    // BT8: about 5 a second each with up to three building, then less as the session fills, so movement for six stays
    // near 15 a second of the room's 60 (blocks, joins and the pieces keep the rest)
    function moveMs() { var n = memberCount(); return n <= 3 ? MOVE_MS : n === 4 ? 250 : n === 5 ? 333 : 400; }
    var lastStatusAt = 0, lastForceAt = 0;
    function pump() {
      while (urgent.length && send(urgent[0])) urgent.shift();
      if (urgent.length) return;
      var t = now();
      if (me.status === 'in') {
        if (t - lastBlocksAt >= BLOCK_MS) { lastBlocksAt = t; flushBlocks(); resendLost(); }
        sendPiece();
        // (lastPos: none yet while a gateway trip's new level loads, though a join asks for a position: stage 3's check)
        if (server && server.ready && server.posChanged && server.lastPos && t - lastMoveAt >= moveMs()) {
          if (send({ t: 'm', w: S.w, p: server.lastPos.slice() }, KEEP_MOVE)) { server.posChanged = false; lastMoveAt = t; }
          else stats.held++;
        }
      }
      if (me.status === 'joining' && t - me.progressAt > WAIT_MS) askAgain();
      if (t - lastStatusAt > 250) {   // the status lines as they should read (again every 2 s: a world opening clears them)
        lastStatusAt = t;
        var force = t - lastForceAt > 2000;
        if (force) lastForceAt = t;
        refreshStatus(force);
      }
    }
    setInterval(pump, 25);
    setInterval(drawOthers, DRAW_MS);

    var lastWorldName = null, fallbackWorld = null;
    return {
      open: openLocal,
      ui: tileTogether,
      skin: skinBytes,
      setBuilder: function (b) { myBuilder = cleanBuilder(b); },
      gateway: ownerEntered,
      opened: worldOpenedInGame,
      host: function (kind, m) {   // the host's stage 2 answers
        if (kind === 'session-trip') sessionTrip(m);
        else if (kind === 'world-fetched') worldFetched(m);
        else if (kind === 'world-fetch-failed') { if (m && me.trip) tripFailed(m.uri, m.reason); }
        else if (kind === 'saved-quietly') savedQuietly(m);
        else if (kind === 'world-recorded') worldRecorded(m);
        else if (kind === 'may-join') mayJoinAnswer(m);            // private worlds stage 3 (S3-1)
        else if (kind === 'session-remove') removeByName(m);       // S3-8
        else return false;
        return true;
      },
      isLocal: function (url) { return String(url).indexOf('//' + LOCAL_HOST + ':') >= 0; },
      active: function () { return me.status !== 'alone'; },
      // the recipe of the session's world (MT4), while this copy is in the session: a save keeps it
      recipe: function () { return me.status === 'in' && S ? S.recipe : null; },
      // the address of the world a save is of: the session's while in one (stage 3), else the open world's
      worldUri: function () { return me.status === 'in' && S ? S.uri || null : worldUri; },
      saveWorld: saveWorld,
      worldOpened: function (name, bytes) { lastWorldName = String(name || '').replace(/\.cw$/i, ''); if (bytes) fallbackWorld = bytes; },
      api: {
        start: start, join: join, leave: leave, save: saveWorld,
        state: function () {
          return { live: live.mode, you: live.you, here: live.here.slice(), status: me.status,
            session: S ? { w: S.w, starter: S.starter, owner: ownerId(), members: memberIds(), names: S.names, signed: S.signed,
              builder: S.builder, removed: Object.keys(S.removed), name: S.name, uri: S.uri, trip: !!S.trip, recipe: S.recipe,
              private: sessionPrivate(), access: accessOf(S.uri) } : null,
            worldUri: worldUri,
            builder: myBuilder, arrivedAt: me.arrivedAt || null, moveMs: moveMs(), screen: ui.screen, saving: !!saving,
            others: Object.keys(others).map(function (id) { return { id: id, eid: others[id].eid, name: others[id].name, inGame: others[id].inGame }; }),
            ready: !!(server && server.ready), pending: Object.keys(pending).length, outstanding: outstanding.length,
            stats: JSON.parse(JSON.stringify(stats)) };
        },
        // for the checks: the session's world as this copy holds it
        modelSum: function () {
          if (!model) return null;
          var h = 2166136261, b = model.blocks;
          for (var i = 0; i < b.length; i++) { h ^= b[i]; h = Math.imul(h, 16777619); }
          return h >>> 0;
        },
        worldFacts: function (u8) {
          return World.fromFile(u8, 'test').then(function (w) {
            var defs = {};
            Object.keys(w.defs).forEach(function (k) { defs[k] = w.defs[k].name; });
            return { X: w.X, Y: w.Y, Z: w.Z, defs: defs, colours: w.colours, props: w.props, spawn: w.spawn, weather: w.weather };
          });
        },
        nbtRoundTrip: function (u8) { return gunzip(u8).then(function (raw) { var out = nbtWrite(nbtRead(raw)); return out.length === raw.length && out.every(function (v, i) { return v === raw[i]; }); }); },
        sha256: sha256,
        describe: function () { return uiNow(); },
        act: act,
        status: statusLines,
        rawSend: function (data) { return send(data); },   // for the checks: a message as a tampered copy might send it
        apartFrom: function (u8, t, taken) { return World.fromFile(u8, 'test').then(function (w) { return apartFrom(w, t, taken); }); }
      }
    };
  })();
  window.__blocksTogether = together.api;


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
