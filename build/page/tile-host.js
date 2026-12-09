// Thunderbird Blocks: the page side of ClassiCube's connection points.
// Loaded before ClassiCube.js. With no host answering, the game runs offline, single-player,
// starting in the Soria Moria world that ships with the tile.
//
// Host messages: the shared layer (CC6), so the name is neutral ("blocks"), not branded.
// DRAFT, not a standard yet; to line up later with the Game Host Kit or a Tiles Protocols module.
// They travel the way the tile loaders pass messages between a tile and its host (as Raku's ways,
// sprite games and renderers do): { action: 'tiles-protocol-up-blocks-payload', payload } going up,
// { action: 'tiles-protocol-down-blocks-payload', payload } coming down. payload.kind says which:
//
//   tile -> host  hello        { v: 1 }
//   host -> tile  welcome      { host?, username?, server?: { mppass, ip, port },
//                                world?: { name, bytes, pack?, uri?, arrive? }, worlds?: true, pack? }
//                              (host: who the host is, e.g. 'raku'; the tile then leaves out "Open in Raku";
//                              pack: the pack the player chose last time, 'storybook' or 'winter', remembered by the host
//                              because a tile's own storage may not last (in Raku it starts empty on every load);
//                              world.pack: the pack that world names, which wins over the remembered one;
//                              world.uri: the world's address, if the host keeps it as a record (round 9);
//                              world.arrive: the gateway a traveller arrives through, see "Gateways" below)
//   tile -> host  net-open     { id, url }          (only after a welcome with server)
//   tile -> host  net-send     { id, bytes }
//   tile -> host  net-close    { id }
//   host -> tile  net-opened   { id }
//   host -> tile  net-data     { id, bytes }
//   host -> tile  net-closed   { id }
//   tile -> host  world-saved  { name, bytes, size: { x, y, z }, poster?: { bytes, type, width, height }, pack?,
//                                gateways }
//                              (only after a welcome with worlds: true; bytes: the .cw file as the game wrote it;
//                              size: the world in blocks, x and z across, y up; poster: a JPEG of the view when it
//                              was saved, without the menus or the held block, at most POSTER_MAX pixels a side;
//                              left out if the game drew no frame in time, e.g. the tile had lost focus)
//   host -> tile  world-load   { name, bytes, pack?, uri?, arrive? } (any time after welcome; the game loads it, and
//                              saving it again later offers the same name; pack: the pack the world names, switched
//                              to first; uri and arrive as in the welcome's world)
//   tile -> host  pack-chosen  { pack }             (after any welcome: the player picked a pack in "Change texture
//                              pack"; pack: 'storybook' or 'winter', or null for a pack of their own (its name isn't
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
// Music and sounds (round 7) ship in the tile and never touch the host: see "5. Music and sounds" below.
//
// Building together (version 8, stage 1): in a Raku room that shares the tile live, the copies build in one world. The
// tile speaks the rooms' `live` envelope ('tiles-protocol-up-live-payload' / '…-down-live-payload', live-talk.js's wire)
// beside these messages; its game connects to a small server inside this page. See "6. Building together" below.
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
    wasm:  'static/ClassiCube.wasm.bin',
    world: 'static/soria-moria.cw.bin'
  };
  var START_WORLD_NAME = 'soria-moria.cw';
  // The packs that ship in the tile (round 8), in "Change texture pack" by their file names (shown without ".zip").
  // The first is also the base every pack is laid over (the game's texpacks/default.zip, hidden in that list).
  var PACKS = [
    { id: 'storybook', file: 'Storybook.zip', path: 'static/packs/storybook.zip.bin' },
    { id: 'winter',    file: 'Winter.zip',    path: 'static/packs/winter.zip.bin' }
  ];
  function packById(id)     { for (var i = 0; i < PACKS.length; i++) if (PACKS[i].id === id) return PACKS[i]; return null; }
  function packByFile(file) {
    for (var i = 0; i < PACKS.length; i++) if (PACKS[i].file.toLowerCase() === String(file || '').toLowerCase()) return PACKS[i];
    return null;
  }
  var currentPack = PACKS[0].id;   // the pack in use: an id above, or null for a pack of the player's own
  // Music (round 7): kind 1 folk, 2 ambient, in the order the game counts them; each file labelled like the others.
  // Fetched only when the game asks for that piece (never before the player's first click or key).
  var MUSIC = {
    1: ['static/music/folk-1.ogg.bin', 'static/music/folk-2.ogg.bin', 'static/music/folk-3.ogg.bin'],
    2: ['static/music/ambient-1.ogg.bin', 'static/music/ambient-2.ogg.bin', 'static/music/ambient-3.ogg.bin']
  };
  // The footsteps and block sounds: one labelled file holding them all (see make_tile.py), read after the first click.
  var SOUNDS_FILE = 'static/sounds.bin';
  var FADE_S = 2;              // fading out on pause, and back in
  // The arrow keys look around: tile hosts refuse pointer lock, so the game turns the view only while the right
  // button is held and dragged (the patch, Window_Web.c); the arrows turn too.
  // Round 8: Fancy lighting, so the torch, the lantern and the portal pane light what's around them.
  var DEFAULT_OPTIONS = 'viewdist=400\ngui-showfps=False\ngfx-lightingmode=Fancy\n' +
    'key-LookUp=Up\nkey-LookDown=Down\nkey-LookLeft=Left\nkey-LookRight=Right\n';

  // Play in Raku (About screen): the tile's own address, opened in Raku in a new tab. Not offered inside Raku:
  // its loading server puts each tile on a name under tiles.lexicographer.space (or tile1 to tile5 under
  // tiles.thunderbird.cafe, the older entry point), and later Raku's welcome will say host: 'raku'.
  var TILE_URI = 'at://did:plc:6vxjigxrqizmbo56gojxico3/ing.dasl.masl/3n3zem5m6qktq';
  var RAKU_LINK = 'https://raku.lexicographer.space/#t=' + encodeURIComponent(TILE_URI) + '&a=0';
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
  var worldReady = fetchLabelled(FILES.world).catch(function (e) { console.warn(e); return null; });

  // ---- 1. Downloads: only the tile's own files; everything else is refused quietly ----
  function sameOrigin(url) {
    // compare with the page's own URL (location.origin is "null" in a sandboxed frame)
    try { return new URL(url, location.href).origin === new URL(location.href).origin; } catch (e) { return false; }
  }
  function tileHttp(url) {
    if (sameOrigin(url)) return null;               // let the game fetch its own files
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
        if (poster) m.poster = poster;
        if (currentPack) m.pack = currentPack;
        post('world-saved', m);
      });
    },
    poster: takePoster,
    load: function (name, bytes, pack, uri, arrive) {
      if (!running) { pendingWorld = { name: name, bytes: bytes, pack: pack, uri: uri, arrive: arrive }; return; }
      if (together.active()) return;   // in a session the session's world stays (stage 2 decides what a host's world does)
      together.worldOpened(name);
      if (packById(pack) && pack !== currentPack) setPack(packById(pack));
      var path = safeWorldPath(name);
      window.CCFS.writeFile(path, new Uint8Array(bytes));
      worldUri = typeof uri === 'string' ? uri : null;
      setArrival(arrive, true);
      withCString(path, function (p) { _Tile_LoadWorld(p); });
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
    },
    entered: function (g) {
      // building together: a gateway trip in a session is stage 2's (BT10); until then gateways rest in a session
      if (together.active()) return;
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
  function setPack(p) {
    currentPack = p.id;
    withCString(p.file, function (c) { _Tile_SetPack(c); });
  }
  function packChosen(file) {
    var p = packByFile(file);
    currentPack = p ? p.id : null;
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
    state: function () { return inRaku() ? 0 : 1; },   // 0: say nothing, 1: offer Raku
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

  // ---- 6. Building together (stage 1: the local server, the room's events, the snapshot; BT16 to BT18) ----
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
  // Stage 1 has no buttons: window.__blocksTogether.start() / .join() / .leave() (the test room page presses them;
  // stage 2 adds Build together and Join).
  //
  // The events (BT18), the `data` of each live message:
  //   { t: 'start', name, size, who }    the first in the order while no session is going wins; its number is the
  //                                       session's world number w, carried by every later event
  //   { t: 'join', w, who } / { t: 'leave', w }
  //   { t: 'here', w, name, starter, names }  the copies in a session, when someone new arrives in the room (the room
  //                                       keeps nothing, so a newcomer learns of a session going on this way)
  //   { t: 'b', w, c: [x, y, z, id, ...] }   block changes, about every tenth of a second (air is 0)
  //   { t: 'm', w, p: [x, y, z, yaw, pitch] } where the sender is, about 5 a second, in the protocol's own units
  //   { t: 'c', w, text }                 a line of chat
  //   { t: 'offer', w, for }              a copy in the session offering a newcomer the world; the first in the order sends
  //   { t: 'snap', w, for, upto, i, of, len, sha, bytes } the world as a gzipped ClassicWorld file in pieces (base64);
  //                                       upto: the offer's number (events after it are applied after the world arrives)
  // `who` is the sender's player name (the welcome's username, as the game shows it); stage 2 colours it (BT6).
  // Movement and the pieces stay inside the room's allowance (10 a second, bursts of 30) with a few kept back, so a
  // block change or a join is never refused (Pong's B3); the pieces keep to about half the room's 128 KB a second.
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
    var SAVE_PATH = 'together.cw';         // the game writes the world a session starts from here (outside maps/)
    var BUILTIN_MAX = 65;                  // blocks 0 to 65 need no definition (CustomBlocks, level 1)
    var now = function () { return (window.performance && performance.now) ? performance.now() : Date.now(); };

    var live = { mode: 'none', you: null, here: [] };   // mode 'room' once a page has said who's here
    var S = null;          // the session, as every copy in the room sees it from the order
    var me = { status: 'alone' };   // alone | starting | joining | loading | in
    var model = null;      // the session's world (this copy's copy), once in
    var server = null;     // the connection from this copy's game, once in
    var stats = { sent: 0, limits: [], held: 0, piecesSent: 0, piecesGot: 0, joins: 0, joinMs: null, maxJson: 0, snapSent: [], rtt: [] };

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
      ['InventoryOrder', 1], ['EnvColors', 1], ['EnvMapAspect', 1], ['EnvWeatherType', 1], ['SetSpawnpoint', 1]];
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
      if (w.reach != null) { var r = pkt(3); p8(r, 0x12); p16(r, w.reach); this.write(r.b); }
      var ids = Object.keys(w.defs).map(Number).sort(function (a, b) { return a - b; });
      ids.forEach(function (k) { self.write(defPacket(w.defs[k])); });
      // one pane in the inventory (the game places the one that suits; round 8)
      if (w.defs[67] && w.defs[67].name === 'Portal pane-NS') self.write(Uint8Array.of(0x2C, 68, 0));
      // the level: the blocks gzipped behind their count, in pieces of 1024
      var raw = new Uint8Array(4 + w.blocks.length);
      new DataView(raw.buffer).setInt32(0, w.blocks.length); raw.set(w.blocks, 4);
      this.levelCopied = true; this.later = [];   // changes from here on follow the level (setBlock)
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
        var s = w.spawn, sx = s.x * 32 + 16, sy = s.y * 32 + 51, sz = s.z * 32 + 16;
        var sp = pkt(9); p8(sp, 0x2E); p16(sp, sx); p16(sp, sy); p16(sp, sz); p8(sp, s.yaw); p8(sp, s.pitch); self.write(sp.b);
        var me7 = pkt(74); p8(me7, 0x07); p8(me7, 255); pStr(me7, myName()); p16(me7, sx); p16(me7, sy); p16(me7, sz);
        p8(me7, s.yaw); p8(me7, s.pitch); self.write(me7.b);
        self.ready = true;
        self.later.forEach(function (b) { self.write(b); }); self.later = [];
        Object.keys(others).forEach(function (k) { if (others[k].pos) showOther(k); });
        stats.inAt = now();
      });
    };
    Server.prototype.setBlock = function (x, y, z, id) {
      if (!this.levelCopied) return;   // the level, when it's sent, already holds it
      var p = pkt(8); p8(p, 0x06); p16(p, x); p16(p, y); p16(p, z); p8(p, id);
      if (this.ready) this.write(p.b); else this.later.push(p.b);
    };
    Server.prototype.chat = function (text, system) {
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
    function showOther(id) {
      var o = others[id];
      if (!o || !server || !server.ready || !o.last) return;
      var p = pkt(74); p8(p, 0x07); p8(p, o.eid); pStr(p, o.name);
      p16(p, o.last[0]); p16(p, o.last[1]); p16(p, o.last[2]); p8(p, o.last[3]); p8(p, o.last[4]);
      server.write(p.b); o.inGame = true; o.shown = o.last.slice();
    }
    function removeOther(id) {
      var o = others[id];
      if (!o) return;
      if (o.inGame && server && server.ready) server.write(Uint8Array.of(0x0C, o.eid));
      delete eids[o.eid]; delete others[id];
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
    function onPresence(joined) {
      if (!S) return;
      // someone new in the room (or back after a reload): the copies in the session say what's going on, since the room
      // keeps nothing; the newcomer takes the first such line in the order
      if (me.status === 'in' && joined.some(function (id) { return id !== live.you && !S.members[id]; })) {
        var names = {};
        Object.keys(S.members).forEach(function (id) { names[id] = S.names[id] || DEFAULT_NAME; });
        sendSoon({ t: 'here', w: S.w, name: S.name, starter: S.starter, names: names });
      }
      Object.keys(S.members).forEach(function (id) {
        if (live.here.indexOf(id) < 0) memberGone(id);
      });
      if (!Object.keys(S.members).length) S = null;
    }
    function memberGone(id) {
      if (!S || !S.members[id]) return;
      delete S.members[id];
      removeOther(id);
      if (me.status === 'in' && server && server.ready && id !== live.you) server.chat((S.names[id] || 'Someone') + ' left', true);
    }

    var buffered = [];     // a newcomer's events while the world is on its way
    function onMessage(n, from, data) {
      if (!data || typeof data.t !== 'string' || !isInt(n) || typeof from !== 'string') return;
      var t = data.t;
      if (t === 'start') {
        if (S && sessionAlive()) {
          if (from === live.you && me.status === 'starting') { me.status = 'alone'; join(); }   // someone else's came first
          return;
        }
        S = { w: n, starter: from, members: {}, names: {}, offers: {}, name: cleanText(data.name, 64) };
        S.members[from] = true; S.names[from] = cleanWho(data.who);
        if (from === live.you && me.status === 'starting') beginAsStarter();
        return;
      }
      if (t === 'here') {   // a session that started before this copy arrived (see onPresence)
        if ((S && sessionAlive()) || !isInt(data.w) || !data.names || typeof data.names !== 'object') return;
        var ids = Object.keys(data.names).slice(0, 16);
        S = { w: data.w, starter: typeof data.starter === 'string' ? data.starter : from, members: {}, names: {}, offers: {}, name: cleanText(data.name, 64) };
        ids.forEach(function (id) { S.members[id] = true; S.names[id] = cleanWho(data.names[id]); });
        S.members[from] = true;
        if (!sessionAlive()) S = null;
        return;
      }
      if (!S || data.w !== S.w) return;
      if (t === 'join') {
        S.members[from] = true; S.names[from] = cleanWho(data.who); delete S.offers[from];
        if (from === live.you) {
          if (me.status === 'joining') { me.joinN = n; me.upto = null; me.sender = null; me.pieces = null; me.progressAt = now(); buffered = []; }
          return;
        }
        if (me.status === 'in') {
          addOther(from, S.names[from]); sendSoon({ t: 'offer', w: S.w, for: from });
          if (server) server.posChanged = true;   // so the newcomer sees this copy's player standing still too
        }
        return;
      }
      if (t === 'leave') { memberGone(from); return; }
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
      if (t !== 'b' && t !== 'm' && t !== 'c') return;
      if (!S.members[from]) return;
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
        if (text && server && server.ready) server.chat((S.names[from] || 'Someone') + ': ' + text, false);
      }
    }

    // ---- starting, joining, leaving ----
    function start() {
      if (live.mode !== 'room' || me.status !== 'alone' || !running) return false;
      if (S && sessionAlive()) return join();
      me.status = 'starting';
      sendSoon({ t: 'start', name: cleanText(worldNameNow(), 64), size: worldSize(), who: myName() });
      return true;
    }
    function worldNameNow() { return lastWorldName || 'A world'; }
    function beginAsStarter() {
      // the world as the game has it now becomes the session's; the game then connects to this page's server
      var bytes = null;
      try { if (withCString(SAVE_PATH, function (c) { return _Tile_TogetherWriteWorld(c); }) === 0) bytes = window.CCFS.readFile(SAVE_PATH); } catch (e) { console.warn(e); }
      if (!bytes) { me.status = 'alone'; sendSoon({ t: 'leave', w: S.w }); return; }
      me.status = 'loading'; buffered = [];
      enterGame();
      World.fromFile(bytes, S.name).then(function (w) { model = w; settle(); }, function (e) {
        console.warn('together: ' + e); leave();
      });
    }
    function join() {
      if (live.mode !== 'room' || me.status !== 'alone' || !running || !S || !sessionAlive()) return false;
      me.status = 'joining'; me.tries = 0; me.joinAsked = now(); stats.joins++;
      sendSoon({ t: 'join', w: S.w, who: myName() });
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
      Object.keys(S.members).forEach(function (id) { if (id !== live.you) addOther(id, S.names[id]); });
      list.forEach(function (e) { if (S.members[e.from] || e.data.t === 'b') apply(e.n, e.from, e.data); });
      if (me.joinAsked) { stats.joinMs = Math.round(now() - me.joinAsked); me.joinAsked = 0; }
      if (server && server.waiting) server.sendWorld();
    }
    function enterGame() {
      try { withCString(LOCAL_HOST, function (c) { _Tile_TogetherJoin(c, LOCAL_PORT); }); } catch (e) { console.warn(e); }
    }
    function askAgain() {
      if (++me.tries > TRIES) { giveUp('nobody sent the world'); return; }
      me.joinN = null; me.upto = null; me.sender = null; me.pieces = null; me.progressAt = now(); buffered = [];
      me.status = 'joining';
      sendSoon({ t: 'join', w: S.w, who: myName() });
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
      me = { status: 'alone' };
      Object.keys(others).forEach(removeOther);
      batch = {}; pending = {}; outstanding = []; buffered = []; snaps = []; model = null;
      if (!wasInGame) { if (server) { server.close(); server = null; } return; }
      try { _Tile_TogetherLeave(); } catch (e) { console.warn(e); }
      if (server) { server.close(); server = null; }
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

    // ---- the clock: what goes out, and when ----
    var lastBlocksAt = 0, lastMoveAt = 0;
    function pump() {
      while (urgent.length && send(urgent[0])) urgent.shift();
      if (urgent.length) return;
      var t = now();
      if (me.status === 'in') {
        if (t - lastBlocksAt >= BLOCK_MS) { lastBlocksAt = t; flushBlocks(); resendLost(); }
        sendPiece();
        if (server && server.ready && server.posChanged && t - lastMoveAt >= MOVE_MS) {
          if (send({ t: 'm', w: S.w, p: server.lastPos.slice() }, KEEP_MOVE)) { server.posChanged = false; lastMoveAt = t; }
          else stats.held++;
        }
      }
      if (me.status === 'joining' && t - me.progressAt > WAIT_MS) askAgain();
    }
    setInterval(pump, 25);
    setInterval(drawOthers, DRAW_MS);

    var lastWorldName = null, fallbackWorld = null;
    return {
      open: openLocal,
      isLocal: function (url) { return String(url).indexOf('//' + LOCAL_HOST + ':') >= 0; },
      active: function () { return me.status !== 'alone'; },
      worldOpened: function (name, bytes) { lastWorldName = String(name || '').replace(/\.cw$/i, ''); if (bytes) fallbackWorld = bytes; },
      api: {
        start: start, join: join, leave: leave,
        state: function () {
          return { live: live.mode, you: live.you, here: live.here.slice(), status: me.status,
            session: S ? { w: S.w, starter: S.starter, members: Object.keys(S.members), names: S.names } : null,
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
        sha256: sha256
      }
    };
  })();
  window.__blocksTogether = together.api;

  // ---- Messages from the host ----
  window.addEventListener('message', function (ev) {
    if (!host || ev.source !== host) return;
    var d = ev.data;
    if (!d || d.action !== DOWN || !d.payload || typeof d.payload.kind !== 'string') return;
    var m = d.payload, kind = m.kind;

    if (kind === 'welcome') {
      if (started || welcome) return;            // too late, or already welcomed
      welcome = m;
      start();
      return;
    }
    if (!welcome) return;
    var s = sockets[m.id];
    if (kind === 'net-opened' && s) { s.readyState = OPEN; if (s.onopen) s.onopen({}); }
    else if (kind === 'net-data' && s && m.bytes) { if (s.onmessage) s.onmessage({ data: m.bytes }); }
    else if ((kind === 'net-closed' || kind === 'net-error') && s) { delete sockets[m.id]; s._fail(); }
    else if (kind === 'world-load' && m.bytes) { tileWorlds.load(m.name, m.bytes, m.pack, m.uri, m.arrive); }
    else if (kind === 'note' && typeof m.text === 'string') { note(m.text); }
    else if (kind === 'step-out' && running) { setArrival({ box: m.box, axis: m.axis }, false); }
    else if (kind === 'save-world' && running) {
      var failed = true;
      try { failed = _Tile_SaveWorld() !== 0; } catch (e) { }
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

    Promise.all([filesReady, worldReady]).then(function (got) {
      var wasm = got[0][0], packBytes = got[0].slice(1), soriaMoria = got[1];
      // the starting world: the host's, else Soria Moria (singleplayer only)
      var start = null;
      if (!online) {
        if (welcome && welcome.world && welcome.world.bytes) {
          start = { name: welcome.world.name, bytes: welcome.world.bytes, pack: welcome.world.pack, arrive: welcome.world.arrive };
          worldUri = typeof welcome.world.uri === 'string' ? welcome.world.uri : null;
        }
        else if (soriaMoria) start = { name: START_WORLD_NAME, bytes: soriaMoria };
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
          // does the host keep the worlds it is handed? (if not, the save screen says saves last this visit only)
          _Tile_SetHostKeepsWorlds(welcome && welcome.worlds ? 1 : 0);
          if (!start) return;
          var path = safeWorldPath(start.name);
          together.worldOpened(start.name, start.bytes);
          window.CCFS.writeFile(path, new Uint8Array(start.bytes));
          withCString(path, function (p) { _Tile_SetStartWorld(p); });
          setArrival(start.arrive, true);
        },
        print: function (t) { console.log(t); },
        printErr: function (t) { console.warn(t); },
        setStatus: setStatus,
        monitorRunDependencies: function () { },
        postRun: [function () {
          // main loop is up; let the first world settle before loading any world the host sends later
          setTimeout(function () {
            running = true;
            if (pendingWorld) { var w = pendingWorld; pendingWorld = null; tileWorlds.load(w.name, w.bytes, w.pack, w.uri, w.arrive); }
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
  document.getElementById('canvas').addEventListener('pointerdown', function (e) {
    if (e.pointerType === 'mouse' && e.button === 2) { try { e.target.setPointerCapture(e.pointerId); } catch (x) { } }
  });
  // In a framed tile, a press doesn't move the keyboard into the frame (the game cancels the press's default
  // action), so the keys would never reach the game: take the focus ourselves on every press.
  function takeFocus() { try { window.focus(); document.getElementById('canvas').focus({ preventScroll: true }); } catch (e) { } }
  window.addEventListener('pointerdown', takeFocus, true);
  window.addEventListener('touchstart', takeFocus, { capture: true, passive: true });

  // Say hello; start offline if nobody answers in time.
  post('hello', { v: 1 });
  setTimeout(start, host ? WELCOME_WAIT_MS : 0);
})();
