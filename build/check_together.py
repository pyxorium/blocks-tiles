"""Building together (Thunderbird Blocks stages 1 to 3; Mandala Blocks' round, MT7): copies of a blocks tile in a test
room build in one world. Any blocks tile whose game is built with CC_TILE_TOGETHER (both pages share build/together.js).

Usage: python3 -I check_together.py TILE_DIR OUT_PREFIX [--overlay DIR] [--delays 0,50,100,200] [--break NAME]
                                    [--worlds WORLDS_DIR] [--parts 1,2,3,spread,lead,recipe,mandala,private,address,cap]
                                    [--cap-delays 0,100]
  TILE_DIR   a tile folder built with the CC_TILE_TOGETHER game (make_tile.py, or version 7's files with the new
             ClassiCube.js, static/ClassiCube.wasm.bin, tile-host.js and index.html in --overlay)
  --delays   the test room's delay per hop (ms), one full run each (Pong's P19: copy 1 plays the room's host)
  --break    run once on deliberately broken code (see BREAKS) and expect the check to fail
  --worlds   portal_worlds.py's folder: its edge.cw (no block definitions) checks that a world without our blocks gets them;
             stage 2's and 3's parts need it too (one-door.cw, two-gates.cw and expected.json: the gateway trip, arriving apart)
  --parts    which parts run: 1 (stage 1: the events, the snapshot; two copies, then three), 2 (stage 2: the controls,
             names, Builders, arriving apart, Remove, the gateway trip; three copies), 3 (stage 3: saving in a session,
             "Sam saved ..." to everyone, session-state for the host; two copies), cap (six copies building and a
             seventh turned away, movement stepping down); spread (Mandala Blocks' round, MT7: three copies through a
             gateway arrive apart on one side, facing away; needs --worlds); lead (MT7: the yellow line when the
             session's lead changes, and back); recipe (MT4: a rolled world's recipe travels with the session, in start
             and to a late arrival, comes back to the page on leaving, and is dropped after a gateway trip: a stand-in
             `togetherPage` on Thunderbird Blocks; on Mandala Blocks its own: the rolled starting world walked into,
             started, joined, a late arrival, the recipe kept on leaving and in world-saved); mandala (Mandala Blocks
             only, stage 2: MT2 and MT3, the pause menu's buttons clicked where they are drawn: Build together under
             the New world row, View from above and New world alone, New world greyed in a session and View from above
             still opening, for that player alone, the touch "..." screen's button; the other parts run on Mandala
             Blocks too); private (Raku's private worlds stage 3, S3-1 to S3-8: a session on a private world, a
             copy whose host can't open it kept out and not told the title, Join back once added, a trip into a
             private world leaving her behind, session-info and session-remove for the host; three copies);
             address (S3-6: a session started on a world never saved learns its address when its owner saves it);
             1, 2, 3, spread, lead, recipe, mandala, private and address at every delay in --delays, cap at --cap-delays
The test room (page/test-room.html, served by serve_room.py on the tile's own origin) relays the rooms' `live` envelope
in one order with the L6 limits; the checks press the tile's stage 1 hook (window.__blocksTogether) and read the games
through the patch's test exports (Tile_TestGetBlock, Tile_TestOther, Tile_TestWorldSum, Tile_TestEnv, ...)."""
import sys, os, time, json, shutil, tempfile, argparse, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import serve_room
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('tile'); ap.add_argument('out')
ap.add_argument('--overlay'); ap.add_argument('--delays', default='0,50,100,200'); ap.add_argument('--break', dest='brk')
ap.add_argument('--worlds'); ap.add_argument('--parts', default='1,2,3,spread,lead,recipe,mandala,private,address,cap'); ap.add_argument('--cap-delays', default='0,100')
A = ap.parse_args()
PARTS = A.parts.split(',')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOM = os.path.join(HERE, 'page', 'test-room.html')
# Mandala Blocks (it ships the generator) or Thunderbird Blocks
DANGO = os.path.exists(os.path.join(A.tile, 'dango-gen.js'))      # Dango Blocks (its stage 3): Mandala's menus, its own worlds; Walk in glides
MANDALA = DANGO or os.path.exists(os.path.join(A.tile, 'mandala-gen.js'))

# Deliberate breakages (each must make this check fail): text in tile-host.js (or the test room) and its replacement.
BREAKS = {
    # a newcomer applies none of the events that arrived while the world was on its way
    'no-upto': ('tile-host.js', "buffered = buffered.filter(function (e) { return e.n > me.upto; });", "buffered = [];"),
    # another copy's change shown at once over this copy's own change still on its way (the order not respected)
    'no-order': ('tile-host.js', "          if (mine && ks && ks[i] === p.k) delete pending[i];\n          continue;",
                 "          if (mine && ks && ks[i] === p.k) delete pending[i];\n          if (!mine && server && server.ready) server.setBlock(x, y, z, id);\n          continue;"),
    # the server sends no block definitions (the torch and the panes missing in the session)
    'no-defs': ('tile-host.js', "ids.forEach(function (k) { self.write(defPacket(w.defs[k])); });", ""),
    # every offer sends the world, not only the first in the order
    'all-offers': ('tile-host.js', "if (from === live.you && me.status === 'in') startSnapshot(who, n);",
                   "if (me.status === 'in' && S.members[live.you]) startSnapshot(who, S.offers[who].upto);"),
    # the pieces ignore the pace and the tokens kept back (the room's budget)
    'snap-pace': ('tile-host.js', "if (!snaps.length || !S || now() - lastSnapAt < SNAP_MS) return;", "if (!snaps.length || !S) return;"),
    # movement sent with every position the game reports (not thinned to about 5 a second)
    'move-pace': ('tile-host.js', "server.posChanged && t - lastMoveAt >= moveMs()", "server.posChanged"),
    # our blocks not added to a world that lacks them
    'no-our-blocks': ('tile-host.js', "if (!this.defs[66]) this.defs[66] = OUR_LIGHT;", ""),
    # the test room's delay knob doing nothing
    'no-delay': ('room', "function hop(c) { return c.i === 0 ? 0 : delay; }", "function hop(c) { return 0; }"),
    # ---- stage 2 ----
    # everyone arrives on the session's spawn, as in stage 1 (BT19)
    'no-apart': ('tile-host.js', "if (me.arrival !== 'apart' || !S) return null;", "return null;"),
    # names without their colour (BT6)
    'no-colour': ('tile-host.js', "return (S.signed[id] ? '&f' : '&7') + (S.names[id] || DEFAULT_NAME);", "return (S.names[id] || DEFAULT_NAME);"),
    # a removed player's events still applied (BT9)
    'no-remove': ('tile-host.js', "if (S.removed[from]) return;   // BT9: nothing from someone the owner removed, in any copy", ""),
    # no cap: a seventh joins (BT8)
    'no-cap': ('tile-host.js', "if (!S.members[from] && memberCount() >= MAX_BUILDING) {", "if (false) {"),
    # movement not stepping down as the session fills (BT8)
    'no-step': ('tile-host.js', "function moveMs() { var n = memberCount(); return n <= 3 ? MOVE_MS : n === 4 ? 250 : n === 5 ? 333 : 400; }",
                "function moveMs() { return MOVE_MS; }"),
    # the trip goes at once, without the 5 seconds' warning (BT10)
    'no-trip-wait': ('tile-host.js', "            if (left <= 0) {\n", "            if (true) {\n"),
    # anyone walking into a gateway takes the session (BT10's closed door)
    'no-closed-door': ('tile-host.js', "      if (live.you !== ownerId()) {\n        var now2", "      if (false) {\n        var now2"),
    # every player the plain Builder (BT12): no skin name of ours
    'no-skin': ('tile-host.js', "pStr(q, 'tbuilder-' + (cleanBuilder(builder) || 1));", "pStr(q, '');"),
    # no top-right lines telling the room someone is building (BT20)
    'no-status': ('tile-host.js', "      if (live.mode !== 'room' || !S || !sessionAlive()) return ['', ''];", "      return ['', ''];"),
    # ---- stage 3 ----
    # a save in place of the session's world not told to the others (BT26)
    'no-saved': ('tile-host.js', "if (m.inPlace === true && S.uri && m.uri === S.uri) sendSoon(", "if (false) sendSoon("),
    # world-saved without the session's address (the host can't tell whose world it is)
    'no-save-uri': ('tile-host.js', "        if (u) m.uri = u;\n", ""),
    # session-state never told to the host ("Open a world..." never greys)
    'no-state': ('tile-host.js', "      post('session-state', { in: on });", ""),
    # the session's world not named in the game (stage 4: Save level's box came up blank in a session)
    'no-name': ('tile-host.js', "try { withCString(base, function (c) { _Tile_TogetherSetName(c); }); }", "try { }"),
    # ---- Mandala Blocks' round (MT7), in the shared build/together.js ----
    # after a gateway trip everyone stays where the game put them (stage 4's live test: on top of each other)
    'no-spread': ('tile-host.js', "        if (spread) trySpread(pos);\n", ""),
    # the lead changes quietly
    'no-lead': ('tile-host.js', "      if (leadId && o !== leadId) {", "      if (false) {"),
    # ---- private worlds stage 3 (S3-1 to S3-8) ----
    # no gate: anyone in the room joins a private session and sees its name
    'no-gate': ('tile-host.js', "    function canSee() { return !S || accessOf(S.uri) === 'yes'; }", "    function canSee() { return true; }"),
    # someone left behind by a trip into a private world told only "Couldn't follow ..."
    'no-private-trip': ('tile-host.js', "      if (reason === 'private') note(", "      if (false) note("),
    # Ada added meanwhile: the Join screen never asks again
    'no-ask-again': ('tile-host.js', "        if (ui.screen === 'join' && sessionPrivate()) askAccess(S.uri, true);", ""),
    # S3-6: the session never learns the address of a world first saved in it (Mandala's stage 3 finding)
    'no-address': ('tile-host.js', "        else if (!S.uri && live.you === ownerId() && !isPrivateUri(m.uri)) sendSoon(", "        else if (false) sendSoon("),
    # the recipe not sent with the session (MT4)
    'no-recipe': ('tile-host.js', "      if (r) m.recipe = r;\n      sendSoon(m);", "      sendSoon(m);"),
    # ---- Mandala Blocks' round, stage 2 (Mandala Blocks only) ----
    # the page never says New world rests in a session (the game's button stays lit, MT3)
    'no-blocked': ('tile-host.js', "blocked: function () { return together.active() ? 1 : 0; },", "blocked: function () { return 0; },"),
}

results = []
def ok(name, cond, detail=''):
    results.append(bool(cond))
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{detail}]'), flush=True)

def setup():
    overlay, room = A.overlay, ROOM
    if A.brk:
        where, old, new = BREAKS[A.brk]
        tmp = tempfile.mkdtemp()
        if where == 'room':
            text = open(ROOM, encoding='utf-8').read(); assert text.count(old) == 1, A.brk
            room = os.path.join(tmp, 'test-room.html'); open(room, 'w', encoding='utf-8').write(text.replace(old, new))
        else:
            if overlay: shutil.copytree(overlay, tmp, dirs_exist_ok=True)
            src = os.path.join(overlay, where) if overlay and os.path.exists(os.path.join(overlay, where)) else os.path.join(A.tile, where)
            text = open(src, encoding='utf-8').read(); assert text.count(old) == 1, A.brk
            open(os.path.join(tmp, where), 'w', encoding='utf-8').write(text.replace(old, new))
            overlay = tmp
    return serve_room.start(A.tile, overlay, room=room, worlds=A.worlds)

URL, SRV = setup()

def frames(pg): return [e.content_frame() for e in pg.query_selector_all('#copies iframe')]
def wait(pred, secs, step=0.2):
    end = time.time() + secs
    while time.time() < end:
        try:
            if pred(): return True
        except Exception: pass
        time.sleep(step)
    return False
def st(f): return f.evaluate('__blocksTogether.state()')
def ready_alone(f):
    return f.evaluate('typeof __blocksTogether !== "undefined" && __blocksTogether.state().live === "room" && typeof _Tile_TestWorldSum === "function" && _Tile_TestWorldSum() !== 0')
def in_session(f):
    s = st(f)
    return s['status'] == 'in' and s['ready'] and f.evaluate('_Tile_TogetherState()') == 1
def gsum(f): return f.evaluate('_Tile_TestWorldSum() >>> 0')
def msum(f): return f.evaluate('__blocksTogether.modelSum()')
def env(f): return f.evaluate('[0,1,2,3,4,5,6].map(function (i) { return _Tile_TestEnv(i); })')
def block(f, x, y, z): return f.evaluate(f'_Tile_TestGetBlock({x},{y},{z})')
def place(f, cells): f.evaluate('(function (c) { c.forEach(function (b) { _Tile_TestPlace(b[0], b[1], b[2], b[3]); }); })', cells)
def eid_of(f, room_id):
    for o in st(f)['others']:
        if o['id'] == room_id: return o['eid']
    return None
def other(f, eid): return f.evaluate(f'[0,1,2].map(function (i) {{ return _Tile_TestOther({eid}, i); }})')
def chat_lines(f, n=6): return [f.evaluate(f'UTF8ToString(_Tile_TestChatLine({i}))') for i in range(n)]
import re
def plain_lines(f, n=6): return [re.sub('&[0-9a-fA-F]', '', l) for l in chat_lines(f, n)]   # without colour codes (stage 2)
def settled(fs):
    return all(st(f)['pending'] == 0 and st(f)['outstanding'] == 0 for f in fs)
def same(fs):
    s = [gsum(f) for f in fs] + [msum(f) for f in fs]
    return len(set(s)) == 1, s

def run(pg, D):
    tag = f'[{D} ms] '
    pg.goto(f'{URL}/test-room.html?copies=2&delay={D}')
    a, b = frames(pg)
    ok(tag + 'two copies load in the room and play alone (single-player)',
       wait(lambda: ready_alone(a) and ready_alone(b), 60) and st(a)['status'] == 'alone' and a.evaluate('_Tile_TogetherState()') == 0)
    time.sleep(1.5)
    env0 = env(a)
    rid = {'a': st(a)['you'], 'b': st(b)['you']}

    wait(lambda: a.evaluate('__blocksTogether.start()') or st(a)['status'] != 'alone', 10)
    ok(tag + 'Sam starts a session: the game switched to the page\'s own server', wait(lambda: in_session(a), 30), st(a))
    ok(tag + "Sam's game shows the session's world (the game's blocks = the server's)", wait(lambda: gsum(a) == msum(a), 10), (gsum(a), msum(a)))
    ok(tag + "the world's colours and edge are kept in the session", env(a) == env0, (env(a), env0))

    wait(lambda: b.evaluate('__blocksTogether.join()') or st(b)['status'] != 'alone', 10)
    ok(tag + 'Robin joins and gets the world', wait(lambda: in_session(b), 40), st(b))
    ok(tag + "Robin's world is Sam's (both games and both servers)", wait(lambda: same([a, b])[0], 10), same([a, b])[1])
    sa = st(a)['stats']
    ok(tag + 'one copy sent the world, in several pieces', len(sa['snapSent']) == 1 and sa['snapSent'][0]['of'] > 1 and not st(b)['stats']['snapSent'],
       sa['snapSent'])
    ok(tag + "Robin's game has the torch and one portal pane (block definitions from the server)",
       b.evaluate('[_Tile_TestInventoryHas(66), _Tile_TestInventoryHas(67), _Tile_TestInventoryHas(68)]') == [1, 1, 0],
       b.evaluate('[_Tile_TestInventoryHas(66), _Tile_TestInventoryHas(67), _Tile_TestInventoryHas(68)]'))
    ok(tag + "Robin's colours and edge are the world's", env(b) == env0, (env(b), env0))

    # the round trip, measured while things are quiet: the host's copy is next to the hub; a guest's goes one hop each
    # way (the sandbox's slow frames add the same to both, so the difference is what the room's delay adds)
    if D > 0:
        na, nb = len(st(a)['stats']['rtt']), len(st(b)['stats']['rtt'])
        RY = min(92, a.evaluate('_Tile_WorldSizeY()') - 2)   # under the top of a lower world (Mandala Blocks': 64)
        for k in range(6):
            place(a, [[70 + k, RY, 70, 20]]); place(b, [[70 + k, RY, 72, 20]]); time.sleep(0.4 + 2 * D / 1000)
        wait(lambda: settled([a, b]), 10)
        ra, rb = st(a)['stats']['rtt'][na:], st(b)['stats']['rtt'][nb:]
        extra = statistics.median(rb) - statistics.median(ra) if ra and rb else 0
        ok(tag + "a guest's round trip is two hops longer than the host's", extra >= 2 * D * 0.6, (ra, rb))
        print(f'    {tag}round trips: host {statistics.median(ra):.0f} ms, guest {statistics.median(rb):.0f} ms')

    # blocks both ways (at height 90, or just under the top of a lower world: Mandala Blocks' worlds are 64 high)
    HY = min(90, a.evaluate('_Tile_WorldSizeY()') - 4)
    place(a, [[10 + i, HY, 10, 20] for i in range(10)])
    ok(tag + "Sam's blocks appear in Robin's game", wait(lambda: all(block(b, 10 + i, HY, 10) == 20 for i in range(10)), 5 + D / 50))
    place(b, [[10 + i, HY, 12, 21 + i] for i in range(10)])
    ok(tag + "Robin's blocks appear in Sam's game", wait(lambda: all(block(a, 10 + i, HY, 12) == 21 + i for i in range(10)), 5 + D / 50))
    place(a, [[10, HY, 12, 0]])
    ok(tag + "Sam breaks one of Robin's: gone in Robin's game too", wait(lambda: block(b, 10, HY, 12) == 0, 5 + D / 50))
    # the same block changed by both at once: every copy settles on the order's answer
    for k in range(5):
        x = 40 + k
        pg.evaluate(f'''(function () {{ var f = document.querySelectorAll('#copies iframe');
            f[0].contentWindow._Tile_TestPlace({x}, {HY}, 40, 41); f[1].contentWindow._Tile_TestPlace({x}, {HY}, 40, 42); }})()''')
        time.sleep(0.05)
    wait(lambda: settled([a, b]), 10 + D / 25)
    time.sleep(0.5 + 3 * D / 1000)
    s = same([a, b])
    ok(tag + 'the same block changed by both at once: both games and both servers agree', s[0] and settled([a, b]), s[1])
    ok(tag + 'and they agree on the order\'s answer (one of the two blocks, in every cell)', [block(a, 40 + k, HY, 40) for k in range(5)] == [block(b, 40 + k, HY, 40) for k in range(5)]
       and all(block(a, 40 + k, HY, 40) in (41, 42) for k in range(5)), [block(a, 40 + k, HY, 40) for k in range(5)])

    # movement
    ea = eid_of(b, rid['a'])
    ok(tag + "Robin's game shows Sam's Builder", ea is not None and wait(lambda: next(o for o in st(b)['others'] if o['id'] == rid['a'])['inGame'], 10 + D / 50), st(b)['others'])
    log0 = pg.evaluate('roomLog.length')
    t0 = time.time()
    for k in range(20):
        a.evaluate(f'_Tile_TestMove({100.5 + k * 0.5}, 70, 100.5, 90, 0)'); time.sleep(0.1)
    secs = time.time() - t0
    # counted when the 20 moves end (a player still falling afterwards, as over Mandala Blocks' lower worlds, moves on)
    moves = [r for r in pg.evaluate('roomLog')[log0:] if r['t'] == 'm' and r['from'] == rid['a']]
    near = lambda: abs(other(b, ea)[0] - 110.0) < 0.6 and abs(other(b, ea)[2] - 100.5) < 0.6
    ok(tag + "Sam's Builder moves in Robin's game and arrives where Sam is", wait(near, 3 + D / 100), other(b, ea))
    ok(tag + 'movement thinned to about 5 a second', len(moves) <= secs * 5 + 2 and len(moves) >= 3, f'{len(moves)} in {secs:.1f} s')

    # chat
    a.evaluate('(function (t) { var n = t.length * 4 + 1, p = _malloc(n); stringToUTF8(t, p, n); _Tile_TestSay(p); _free(p); })', 'Hello from Sam')
    ok(tag + "Sam's chat line reaches Robin, with Sam's name", wait(lambda: any('Sam: Hello from Sam' in l for l in plain_lines(b)), 5 + D / 50), chat_lines(b))
    ok(tag + 'and comes back to Sam in the order', wait(lambda: any('Sam: Hello from Sam' in l for l in plain_lines(a)), 5 + D / 50), chat_lines(a))

    # a big change: more than one message's worth
    BY = min(80, a.evaluate('_Tile_WorldSizeY()') - 8)   # Mandala Blocks: 56
    place(a, [[x, BY, 50 + z, 45] for x in range(150) for z in range(10)])
    ok(tag + '1500 blocks at once arrive whole (split into messages under 16 KB)',
       wait(lambda: settled([a, b]) and same([a, b])[0], 15 + D / 20), same([a, b])[1])

    # a late joiner, while Sam keeps building
    pg.evaluate('addCopy()')
    c = frames(pg)[2]
    ok(tag + 'a third copy loads', wait(lambda: ready_alone(c), 60))
    rid['c'] = st(c)['you']
    ok(tag + 'Ada hears of the session going on (the copies in it say so when someone arrives)',
       wait(lambda: (st(c)['session'] or {}).get('w') == st(a)['session']['w'], 10 + D / 50), st(c)['session'])
    snap0 = len(st(a)['stats']['snapSent']) + len(st(b)['stats']['snapSent'])
    log1 = pg.evaluate('roomLog.length')
    JY = min(85, a.evaluate('_Tile_WorldSizeY()') - 6)   # Mandala Blocks: 58
    a.evaluate(f'''window.__keepBuilding = setInterval(function () {{ var k = (window.__kb = (window.__kb || 0) + 1);
        _Tile_TestPlace(20 + (k % 60), {JY}, 20 + Math.floor(k / 60), 1 + (k % 40)); }}, 60)''')
    wait(lambda: c.evaluate('__blocksTogether.join()') or st(c)['status'] != 'alone', 10)
    ok(tag + 'Ada joins late and gets the world in pieces', wait(lambda: in_session(c), 60), st(c))
    time.sleep(1.0)
    a.evaluate('clearInterval(window.__keepBuilding)')
    wait(lambda: settled([a, b, c]), 15)
    time.sleep(1 + 3 * D / 1000)
    s = same([a, b, c])
    ok(tag + "Ada's world is everyone's, with the blocks placed while she was joining", s[0], s[1])
    log = pg.evaluate('roomLog')[log1:]
    snaps = [r for r in log if r['t'] == 'snap']
    senders = set(r['from'] for r in snaps)
    ok(tag + 'one copy sent Ada the world, in more than one piece', len(senders) == 1 and len(snaps) > 1 and
       len(st(a)['stats']['snapSent']) + len(st(b)['stats']['snapSent']) == snap0 + 1, (len(senders), len(snaps)))
    worst = max([sum(r['bytes'] for r in snaps if s0['at'] <= r['at'] < s0['at'] + 1000) for s0 in snaps] or [0])
    most = max([sum(1 for r in snaps if s0['at'] <= r['at'] < s0['at'] + 1000) for s0 in snaps] or [0])
    ok(tag + 'the pieces keep to about half the room\'s budget (at most 64 KB and 6 a second)', worst <= 64 * 1024 and most <= 6, (worst, most))
    ok(tag + 'every message under 16 KB, and the room refused nothing', max(r['bytes'] for r in pg.evaluate('roomLog')) <= 16 * 1024 and pg.evaluate('roomLimits.length') == 0,
       (max(r['bytes'] for r in pg.evaluate('roomLog')), pg.evaluate('roomLimits')))
    print(f'    {tag}Ada joined in {st(c)["stats"]["joinMs"]} ms ({len(snaps)} pieces)')
    ok(tag + "Ada's game shows Sam and Robin once they move", wait(lambda: (a.evaluate('_Tile_TestMove(111, 70, 101, 0, 0)') or True) and
       (b.evaluate('_Tile_TestMove(112, 70, 102, 0, 0)') or True) and len([o for o in st(c)['others'] if o['inGame']]) == 2, 10 + D / 50), st(c)['others'])

    # leaving
    eb, ec = eid_of(a, rid['b']), eid_of(a, rid['c'])
    if eb is None or ec is None: raise Exception('no Builder for Robin or Ada in Sam\'s game')
    b.evaluate('__blocksTogether.leave()')
    ok(tag + 'Robin leaves: back to playing alone', wait(lambda: st(b)['status'] == 'alone' and b.evaluate('_Tile_TogetherState()') == 0, 10))
    # (playing alone again, the game's own physics starts changing a few blocks at once, e.g. grass, so compare what was built)
    cells = [(10 + i, HY, 10) for i in range(10)] + [(10 + i, HY, 12) for i in range(10)] + [(40 + k, HY, 40) for k in range(5)] + \
            [(x, BY, 50 + z) for x in range(0, 150, 7) for z in range(0, 10, 3)] + [(20 + k % 60, JY, 20 + k // 60) for k in range(1, 40)]
    look = lambda f: f.evaluate('(c) => c.map(function (p) { return _Tile_TestGetBlock(p[0], p[1], p[2]); })', cells)
    ok(tag + "and keeps the session's world as it stood (everything built is there)", wait(lambda: look(b) == look(a) and -1 not in look(a) and b.evaluate('_Tile_TestWorldSum()') != 0, 10))
    ok(tag + "Robin's Builder is gone from Sam's game", wait(lambda: other(a, eb)[0] != other(a, eb)[0], 5 + D / 50), other(a, eb))
    pg.evaluate('leaveRoom(2)')
    ok(tag + "Ada leaves the room: her Builder is gone from Sam's game", wait(lambda: other(a, ec)[0] != other(a, ec)[0], 5 + D / 50), other(a, ec))
    place(a, [[60, HY, 60, 49]])
    ok(tag + 'Sam builds on alone in the session', wait(lambda: block(a, 60, HY, 60) == 49 and settled([a]), 5 + D / 50))


# ---------------------------------------------------------------- stage 2 ----------------------------------------------------------------
import math
def cstr(f, expr): return f.evaluate(f'UTF8ToString({expr})')
def status(f, which): return cstr(f, f'_Tile_TestStatus({which})')
def label(f): return cstr(f, '_Tile_TestPauseTogether()')
def press(f, what, arg=0): f.evaluate(f'_Tile_TestTogetherPress({what}, {arg})')
def screen(f): return f.evaluate('__blocksTogether.describe()')
def screen_open(f): return f.evaluate('_Tile_TestTogetherScreen(0)') == 1
def other_name(f, eid, skin=0): return cstr(f, f'_Tile_TestOtherName({eid}, {skin})')
def player(f): return f.evaluate('[0,1,2,3,4].map(function (i) { return _Tile_TestPlayer(i); })')
def blocks_up(pg, copy, kind): return [m['payload'] for m in pg.evaluate('roomBlocks') if m['copy'] == copy and m['kind'] == kind]
def say(f, text): f.evaluate('(function (t) { var n = t.length * 4 + 1, p = _malloc(n); stringToUTF8(t, p, n); _Tile_TestSay(p); _free(p); })', text)
def world_load(pg, i, name, own):   # the room page (the copy's host) hands the copy a world
    b = list(open(os.path.join(A.worlds, name), 'rb').read())
    pg.evaluate("""(a) => { var f = document.querySelectorAll('#copies iframe')[a[0]];
        f.contentWindow.postMessage({ action: 'tiles-protocol-down-blocks-payload', payload: { kind: 'world-load',
          name: a[1], bytes: new Uint8Array(a[2]).buffer, own: a[3] } }, '*'); }""", [i, name, b, own])
def walk_in(f, x, z_from, z_to):   # into a gateway's panes, as check_round9 does
    f.evaluate(f'_Tile_TestMove({x}, 13, {z_from}, 0, 0)'); time.sleep(0.5)
    f.evaluate(f'_Tile_TestMove({x}, 13, {z_to}, 0, 0)'); time.sleep(0.5)
def facing(f, target):   # the game's own direction (Vec3_GetDirVector: x = sin(yaw), z = -cos(yaw)) against the way to target
    p = player(f); yaw = math.radians(p[3])
    dx, dz = target[0] - p[0], target[2] - p[2]; d = math.hypot(dx, dz) or 1
    return (math.sin(yaw) * dx - math.cos(yaw) * dz) / d, d
def game_name(f): return cstr(f, '_Tile_TestWorldName()')   # what Save level's box shows (stage 4)
def session_file(f):   # the session's world as saveWorld names its file: safeWorldPath(S.name) without maps/ and .cw
    n = re.sub(r'[^A-Za-z0-9 _.-]', '_', st(f)['session']['name'] or 'world.cw')
    return re.sub(r'\.cw$', '', n, flags=re.I)
def has_line(f, line, n=8): return any(l == line for l in chat_lines(f, n))

def run2(pg, D):
    tag = f'[{D} ms] '
    if not A.worlds: raise Exception('stage 2 needs --worlds')
    EXP = json.load(open(os.path.join(A.worlds, 'expected.json')))
    pg.goto(f'{URL}/test-room.html?copies=2&delay={D}&typed=3')
    a, b = frames(pg)
    ok(tag + 'S2 two copies in the room, playing alone', wait(lambda: ready_alone(a) and ready_alone(b), 60))
    time.sleep(1.5)
    rid = {'a': st(a)['you'], 'b': st(b)['you']}
    ok(tag + 'S2 the pause menu has the new button: "Build together..." (BT20)', label(a) == 'Build together...', label(a))
    # Sam in his own world (one door), Robin in his (two gates), changed
    world_load(pg, 0, 'one-door.cw', True); world_load(pg, 1, 'two-gates.cw', True)
    ok(tag + 'S2 both worlds open', wait(lambda: a.evaluate('_Tile_TestGetBlock(20,13,30)') in (67, 68) and b.evaluate('_Tile_TestGetBlock(40,13,20)') in (67, 68), 20))
    time.sleep(1)
    b.evaluate('_Tile_TestPlace(10, 13, 10, 1)'); b.evaluate('_Tile_TestChanged(1)')   # as a player's own block sets it
    # Build together
    press(a, -1)
    d = screen(a)
    ok(tag + 'S2 Build together opens its screen: the world, the Builder row, Start / Cancel', screen_open(a) and d and d['title'] == 'Build together in one-door'
       and d['builders'] == 6 and d['buttons'] == ['Start', 'Cancel'], d)
    ok(tag + "S2 the six Builders' pictures are ready, each different", wait(lambda: a.evaluate("""(function () { var p = [0,1,2,3,4,5].map(function (i) {
        return Module.tileTogether.picture(i); }); if (p.some(function (x) { return !x; })) return false;
        var k = p.map(function (x) { return Array.prototype.join.call(x, ','); }); return new Set(k).size === 6 &&
        p.every(function (x) { var o = 0; for (var i = 3; i < x.length; i += 4) o += x[i] > 0; return o > 200; }); })()"""), 10))
    press(a, 1, 1)
    ok(tag + 'S2 a click picks the second Builder (framed)', screen(a)['sel'] == 1, screen(a)['sel'])
    time.sleep(0.5)
    pg.screenshot(path=f'{A.out}-s2-build-together-{D}ms.png')
    press(a, 3, 0)
    ok(tag + 'S2 Start: Sam is in a session, the screen closed', wait(lambda: in_session(a), 30) and wait(lambda: not screen_open(a), 3), st(a))
    picked = blocks_up(pg, 0, 'builder-picked')
    ok(tag + 'S2 the host hears the Builder picked (builder-picked 2)', picked and picked[-1]['builder'] == 2, picked)
    ok(tag + 'S2 no "Server software" line; "You started building together in one-door"',
       wait(lambda: any('You started building together in one-door' in l for l in plain_lines(a)), 10) and not any('Server software' in l for l in plain_lines(a, 10)),
       chat_lines(a, 8))
    ok(tag + 'S2 Sam\'s pause button now reads "Building together..."', label(a) == 'Building together...', label(a))
    # Robin, not in it: the status lines, the button, the note
    ok(tag + 'S2 Robin sees "Sam is building in one-door" and "Esc > Join Sam" top right (BT20)',
       wait(lambda: 'Sam is building in one-door' in status(b, 1) and 'Esc > Join Sam' in status(b, 2), 10 + D / 50), (status(b, 1), status(b, 2)))
    ok(tag + 'S2 and a yellow line once: "Sam started building together in one-door"', has_line(b, '&eSam started building together in one-door'), chat_lines(b, 8))
    ok(tag + 'S2 Robin\'s button reads "Join Sam..."', label(b) == 'Join Sam...', label(b))
    press(b, -1); d = screen(b)
    ok(tag + "S2 Robin's Join screen: his own world changed, so Save and join / Join without saving / Cancel",
       d['title'] == 'Join Sam in one-door' and d['buttons'] == ['Save and join', 'Join without saving', 'Cancel'] and 'two-gates' in d['line'], d)
    ok(tag + "S2 the next free Builder is picked for him (Sam has the second), Sam's name under it (BT21)", d['sel'] == 0 and d['under'][1] == '&fSam', (d['sel'], d['under']))
    time.sleep(0.5)
    pg.screenshot(path=f'{A.out}-s2-join-{D}ms.png')
    press(b, 3, 0)   # Save and join
    ok(tag + 'S2 Save and join asks the host to save quietly, then joins', wait(lambda: in_session(b), 40) and len(blocks_up(pg, 1, 'save-quietly')) == 1, st(b))
    ok(tag + 'S2 "You joined Sam in one-door"', wait(lambda: any('You joined Sam in one-door' in l for l in plain_lines(b)), 10), chat_lines(b))
    ok(tag + "S2 Robin's status line says he's in the session", wait(lambda: 'Building together in one-door' in status(b, 1) and status(b, 2) == '', 5), (status(b, 1), status(b, 2)))
    # arriving apart (BT19)
    sam = player(a)
    time.sleep(1)
    cos, dist = facing(b, sam)
    ok(tag + 'S2 Robin arrives at least about four blocks from Sam (BT19)', dist >= 3.5, (dist, player(b), sam))
    ok(tag + 'S2 and faces him', cos > math.cos(math.radians(30)), (cos, player(b), sam))
    # names, colours and Builders
    ea, eb = eid_of(b, rid['a']), eid_of(a, rid['b'])
    ok(tag + 'S2 Sam over his head in Robin\'s game: white (signed in), his Builder (BT6, BT12)',
       wait(lambda: other_name(b, ea) == '&fSam' and other_name(b, ea, 1) == 'tbuilder-2', 10), (other_name(b, ea), other_name(b, ea, 1)))
    ok(tag + "S2 Robin in Sam's game: white, the first Builder", wait(lambda: other_name(a, eb) == '&fRobin' and other_name(a, eb, 1) == 'tbuilder-1', 10 + D / 50),
       (other_name(a, eb), other_name(a, eb, 1)))
    ok(tag + 'S2 each game wears its own Builder too', other_name(a, 255, 1) == 'tbuilder-2' and other_name(b, 255, 1) == 'tbuilder-1',
       (other_name(a, 255, 1), other_name(b, 255, 1)))
    ok(tag + "S2 the skins came from the tile's own files (the page answered the game)", wait(lambda: st(a)['stats']['skins'] >= 2 and st(b)['stats']['skins'] >= 2, 10),
       (st(a)['stats']['skins'], st(b)['stats']['skins']))
    time.sleep(1)
    pg.screenshot(path=f'{A.out}-s2-names-{D}ms.png')
    # chat
    say(b, 'hi Sam')
    ok(tag + "S2 chat: Robin's line in Sam's game, his name white", wait(lambda: '&fRobin&f: hi Sam' in chat_lines(a), 5 + D / 50), chat_lines(a))
    # a third, typed name
    pg.evaluate('addCopy()'); c = frames(pg)[2]
    ok(tag + 'S2 a third copy (Ada, a typed name)', wait(lambda: ready_alone(c), 60)); rid['c'] = st(c)['you']
    ok(tag + 'S2 Ada hears of the session: her status lines', wait(lambda: 'Sam is building in one-door' in status(c, 1), 10 + D / 50), status(c, 1))
    press(c, -1); d = screen(c)
    ok(tag + "S2 Ada's Join screen: Join / Cancel, the third Builder picked, Sam and Robin under theirs",
       d['buttons'] == ['Join', 'Cancel'] and d['sel'] == 2 and d['under'][1] == '&fSam' and d['under'][0] == '&fRobin' and d['line'].startswith('2 building'), d)
    press(c, 3, 0)
    ok(tag + 'S2 Ada joins', wait(lambda: in_session(c), 60), st(c))
    ec = eid_of(a, rid['c'])
    time.sleep(1)
    ok(tag + 'S2 Ada too arrives apart from Sam, and not where Robin stands', facing(c, player(a))[1] >= 3.5 and
       math.hypot(player(c)[0] - player(b)[0], player(c)[2] - player(b)[2]) >= 1.4 and facing(c, player(a))[0] > math.cos(math.radians(30)),
       (player(a), player(b), player(c)))
    ok(tag + "S2 Ada over her head in Sam's game: grey (a typed name)", wait(lambda: other_name(a, ec) == '&7Ada', 10 + D / 50), other_name(a, ec))
    ok(tag + 'S2 Sam and Robin get a yellow "Ada joined"', has_line(a, '&eAda joined') and has_line(b, '&eAda joined'), (chat_lines(a, 8), chat_lines(b, 8)))
    say(c, 'hello')
    ok(tag + "S2 Ada's chat line, her name grey", wait(lambda: '&7Ada&f: hello' in chat_lines(b), 5 + D / 50), chat_lines(b))
    # the session screen
    press(a, -1); d = screen(a)
    ok(tag + "S2 Sam's session screen: three rows, Remove on Robin's and Ada's only (BT9)", d['title'] == 'Building together in one-door' and len(d['rows']) == 3 and
       [x['remove'] for x in d['ids']] == [0, 1, 1] and d['buttons'] == ['Change Builder...', 'Leave session'] and d['back'] == 1, d)
    time.sleep(0.5)
    pg.screenshot(path=f'{A.out}-s2-session-{D}ms.png')
    press(a, 4)
    press(b, -1); d = screen(b)
    ok(tag + "S2 Robin's session screen: no Remove", [x['remove'] for x in d['ids']] == [0, 0, 0], d)
    # Change Builder
    press(b, 3, 0); press(b, 1, 3); press(b, 3, 0); press(b, 4)
    ok(tag + "S2 Robin changes to the fourth Builder: Sam's game shows it", wait(lambda: other_name(a, eb, 1) == 'tbuilder-4', 10 + D / 50), other_name(a, eb, 1))
    # Remove
    press(a, -1); press(a, 2, 2); press(a, 4)
    ok(tag + 'S2 Sam removes Ada: she plays on alone, told so', wait(lambda: st(c)['status'] == 'alone' and c.evaluate('_Tile_TogetherState()') == 0, 10 + D / 50)
       and wait(lambda: has_line(c, '&eYou were removed from this session'), 5), (st(c)['status'], chat_lines(c, 8)))
    ok(tag + 'S2 Sam and Robin: "Ada was removed from this session", her Builder gone', wait(lambda: has_line(b, '&eAda was removed from this session'), 5 + D / 50)
       and wait(lambda: other(a, ec)[0] != other(a, ec)[0], 5), chat_lines(b, 8))
    joined_again = c.evaluate('__blocksTogether.join()')
    press(c, -1); d = screen(c); press(c, 4)
    ok(tag + "S2 Ada can't join again (Join greyed, \"You were removed from this session\")", not joined_again and d and d['line'] == 'You were removed from this session' and d['off'][:1] == [1], d)
    w = st(a)['session']['w']
    c.evaluate(f'__blocksTogether.rawSend({{ t: "b", w: {w}, c: [5, 13, 5, 41] }})')
    c.evaluate(f'__blocksTogether.rawSend({{ t: "join", w: {w}, who: "Ada", b: 3 }})')
    time.sleep(1.5 + 3 * D / 1000)
    ok(tag + "S2 a removed copy's blocks and joins are ignored by every copy", block(a, 5, 13, 5) != 41 and block(b, 5, 13, 5) != 41 and len(st(a)['session']['members']) == 2,
       (block(a, 5, 13, 5), st(a)['session']['members']))
    # the gateway trip (BT10)
    g1 = EXP['two-gates']['gateways'][0]
    pg.evaluate('(g) => { roomTrip = { uri: "at://test/two-gates", name: "Two gates", arrive: { box: g.box, axis: g.axis } }; roomWorlds["at://test/two-gates"] = "two-gates.cw"; }', g1)
    n0 = len(pg.evaluate('roomLog'))
    walk_in(b, 20.5, 32.5, 30.5)
    ok(tag + 'S2 Robin walks into the gateway: "Only Sam can take the session through a gateway."',
       wait(lambda: has_line(b, '&eOnly Sam can take the session through a gateway.', 6), 5), chat_lines(b, 6))
    ok(tag + 'S2 and nothing goes to the host or the room', not any(m.get('session') for m in blocks_up(pg, 1, 'gateway-entered')) and
       not any(r['t'] in ('trip', 'go') for r in pg.evaluate('roomLog')[n0:]))
    b.evaluate('_Tile_TestMove(24.5, 13, 36.5, 0, 0)')
    a.evaluate('_Tile_TestMove(20.5, 13, 36.5, 0, 0)'); time.sleep(0.5)
    walk_in(a, 20.5, 32.5, 30.5)
    ok(tag + 'S2 Sam walks in: his host hears gateway-entered with session: true', wait(lambda: any(m.get('session') for m in blocks_up(pg, 0, 'gateway-entered')), 5),
       blocks_up(pg, 0, 'gateway-entered'))
    ok(tag + 'S2 everyone gets the warning in the middle: "Sam is taking everyone to Two gates in ... s"',
       wait(lambda: 'Sam is taking everyone to Two gates in' in status(b, 100), 5 + D / 50), status(b, 100))
    ok(tag + 'S2 and a yellow line', has_line(b, '&eSam is taking everyone to Two gates in 5 s', 6), chat_lines(b, 6))
    time.sleep(1)
    pg.screenshot(path=f'{A.out}-s2-trip-{D}ms.png')
    ok(tag + "S2 the trip: both arrive in Two gates (the world from each one's own host)",
       wait(lambda: st(a)['session']['name'] == 'Two gates' and in_session(a) and in_session(b) and gsum(a) == msum(a) == gsum(b) == msum(b) and
            block(a, 40, 13, 20) in (67, 68), 30 + D / 20), (st(a)['session'], gsum(a), msum(a), gsum(b), msum(b)))
    log = pg.evaluate('roomLog')[n0:]
    tr = [r for r in log if r['t'] == 'trip']; go = [r for r in log if r['t'] == 'go']
    ok(tag + 'S2 the trip went about 5 s after the warning', tr and go and go[0]['at'] - tr[0]['at'] >= 4500, [(r['t'], r['at']) for r in tr + go])
    ok(tag + "S2 after the trip, Save level's box holds the new world's name in both games (stage 4)",
       wait(lambda: game_name(a) == game_name(b) == 'Two gates', 5), (game_name(a), game_name(b)))
    ok(tag + 'S2 each copy asked its own host for the world', len(blocks_up(pg, 0, 'world-fetch')) == 1 and len(blocks_up(pg, 1, 'world-fetch')) == 1)
    arr = g1['arrive']['pos']
    near = lambda f: math.hypot(player(f)[0] - arr[0], player(f)[2] - arr[2]) < 0.75
    ok(tag + 'S2 Sam (leading) stands one step out of the matching gateway, Robin a little apart (MT7)',
       wait(lambda: near(a) and math.hypot(player(a)[0] - player(b)[0], player(a)[2] - player(b)[2]) >= 1.4, 10), (player(a), player(b), arr))
    place(a, [[30, 13, 10, 41]])
    ok(tag + 'S2 building goes on in the new world', wait(lambda: block(b, 30, 13, 10) == 41, 5 + D / 50))
    # Leave session through the screen (BT24)
    press(b, -1); press(b, 3, 1)
    ok(tag + "S2 Leave session: Robin plays on alone in the session's world as it stood", wait(lambda: st(b)['status'] == 'alone' and b.evaluate('_Tile_TogetherState()') == 0
       and block(b, 30, 13, 10) == 41, 10), st(b)['status'])
    ok(tag + 'S2 Sam: "Robin left"', wait(lambda: has_line(a, '&eRobin left', 6), 5 + D / 50), chat_lines(a, 6))
    # a host's world-load during a session does nothing (BT25)
    s0 = gsum(a); world_load(pg, 0, 'one-door.cw', True); time.sleep(2)
    ok(tag + "S2 a host's world-load in a session is ignored (BT25)", gsum(a) == s0 and in_session(a))
    # outside a room: no button
    pg2 = pg.context.browser.new_page(); pg2.goto(f'{URL}/')
    wait(lambda: pg2.evaluate('typeof _Tile_TestWorldSum === "function" && _Tile_TestWorldSum() !== 0'), 60); time.sleep(2)
    ok(tag + "S2 outside a room the pause menu is version 7's (no button)", pg2.evaluate('UTF8ToString(_Tile_TestPauseTogether())') == '')
    pg2.close()

def run3(pg, D):
    """Stage 3 (BT26, BT27): world-saved names the session's world; the host's world-recorded in place tells everyone;
    a copy (not in place) tells nobody; session-state goes to the host; save-world in a session saves the session's world."""
    tag = f'[{D} ms] '
    if not A.worlds: raise Exception('stage 3 needs --worlds')
    pg.goto(f'{URL}/test-room.html?copies=2&delay={D}&typed=3')
    a, b = frames(pg)
    ok(tag + 'S3 two copies in the room, playing alone', wait(lambda: ready_alone(a) and ready_alone(b), 60))
    time.sleep(1.5)
    cove = 'at://did:plc:sam/cafe.thunderbird.blocks.world/cove'
    pg.evaluate("""(a) => { var f = document.querySelectorAll('#copies iframe')[0];
        f.contentWindow.postMessage({ action: 'tiles-protocol-down-blocks-payload', payload: { kind: 'world-load',
          name: 'Storybook Cove.cw', bytes: new Uint8Array(a[0]).buffer, own: true, uri: a[1] } }, '*'); }""",
        [list(open(os.path.join(A.worlds, 'one-door.cw'), 'rb').read()), cove])
    ok(tag + 'S3 Sam opens his world (with its address)', wait(lambda: a.evaluate('_Tile_TestGetBlock(20,13,30)') in (67, 68), 20))
    ok(tag + 'S3 session-state: out of a session, told once', wait(lambda: [m['in'] for m in blocks_up(pg, 0, 'session-state')] == [False], 5),
       blocks_up(pg, 0, 'session-state'))
    time.sleep(1)
    wait(lambda: a.evaluate('__blocksTogether.start()') or st(a)['status'] != 'alone', 10)
    ok(tag + 'S3 Sam starts: the session carries the world\'s address', wait(lambda: in_session(a), 40) and st(a)['session']['uri'] == cove, st(a)['session'])
    wait(lambda: b.evaluate('__blocksTogether.join()') or st(b)['status'] != 'alone', 10)
    ok(tag + 'S3 Robin joins', wait(lambda: in_session(b), 60 + D / 10))
    ok(tag + "S3 in a session, Save level's box holds the session's world in both games, not blank (stage 4)",
       wait(lambda: game_name(a) == game_name(b) == session_file(a) != '', 5), (game_name(a), game_name(b), session_file(a)))
    ok(tag + 'S3 session-state: in, told to each host', wait(lambda: [m['in'] for m in blocks_up(pg, 0, 'session-state')] == [False, True]
       and [m['in'] for m in blocks_up(pg, 1, 'session-state')][-1:] == [True], 5), (blocks_up(pg, 0, 'session-state'), blocks_up(pg, 1, 'session-state')))
    # the owner saves in place: everyone hears
    pg.evaluate('(u) => { roomRecorded = { uri: u, title: "Storybook Cove", inPlace: true }; }', cove)
    a.evaluate('__blocksTogether.save()')
    ok(tag + "S3 Sam's save in a session: world-saved names the session's world", wait(lambda: any(m.get('uri') == cove for m in blocks_up(pg, 0, 'world-saved')), 10),
       [m.get('uri') for m in blocks_up(pg, 0, 'world-saved')])
    ok(tag + 'S3 recorded in place: Robin "Sam saved Storybook Cove"', wait(lambda: has_line(b, '&eSam saved Storybook Cove', 6), 10 + D / 50), chat_lines(b, 6))
    ok(tag + 'S3 and Sam "You saved Storybook Cove"', wait(lambda: has_line(a, '&eYou saved Storybook Cove', 6), 5), chat_lines(a, 6))
    ok(tag + 'S3 every copy tells its own host (session-saved, for the link under the card)',
       wait(lambda: blocks_up(pg, 0, 'session-saved')[-1:] == blocks_up(pg, 1, 'session-saved')[-1:] == [{'kind': 'session-saved', 'uri': cove, 'title': 'Storybook Cove', 'who': 'Sam', 'signed': True}], 5),
       (blocks_up(pg, 0, 'session-saved'), blocks_up(pg, 1, 'session-saved')))
    # a credited copy: nobody else hears
    n0 = len(blocks_up(pg, 0, 'session-saved'))
    pg.evaluate('() => { roomRecorded = { uri: "at://did:plc:robin/cafe.thunderbird.blocks.world/copy", title: "My cove", inPlace: false }; }')
    b.evaluate('__blocksTogether.save()')
    ok(tag + "S3 Robin's save names the session's world too", wait(lambda: any(m.get('uri') == cove for m in blocks_up(pg, 1, 'world-saved')), 10))
    time.sleep(2 + D / 100)
    ok(tag + 'S3 a copy (not in place): nobody else told', len(blocks_up(pg, 0, 'session-saved')) == n0 and not has_line(a, '&eRobin saved My cove', 6))
    # the host's save-world in a session (the owner's Save and go): the session's world saved, world-saved follows
    n1 = len(blocks_up(pg, 0, 'world-saved'))
    pg.evaluate("() => { var f = document.querySelectorAll('#copies iframe')[0]; f.contentWindow.postMessage({ action: 'tiles-protocol-down-blocks-payload', payload: { kind: 'save-world' } }, '*'); }")
    ok(tag + "S3 save-world in a session: the session's world saved (world-saved, no world-save-failed)",
       wait(lambda: len(blocks_up(pg, 0, 'world-saved')) > n1, 10) and not blocks_up(pg, 0, 'world-save-failed'), blocks_up(pg, 0, 'world-save-failed'))
    # out again
    b.evaluate('__blocksTogether.leave()')
    ok(tag + "S3 the game's own save in a session works (Tile_SaveWorld, as Save level's screen saves)",
       a.evaluate('_Tile_SaveWorld()') == 0)
    ok(tag + 'S3 session-state: out again after Leave', wait(lambda: [m['in'] for m in blocks_up(pg, 1, 'session-state')][-1:] == [False], 10))

PRIV = 'at:space/did:plc:sam/cafe.thunderbird.blocks.privateWorld/k1/did:plc:sam/cafe.thunderbird.blocks.world/r1'
PRIV2 = 'at:space/did:plc:sam/cafe.thunderbird.blocks.privateWorld/k2/did:plc:sam/cafe.thunderbird.blocks.world/r2'
def world_load_uri(pg, i, name, own, uri, title):   # as world_load, with the world's address (and the name it's saved under)
    b = list(open(os.path.join(A.worlds, name), 'rb').read())
    pg.evaluate("""(a) => { var f = document.querySelectorAll('#copies iframe')[a[0]];
        f.contentWindow.postMessage({ action: 'tiles-protocol-down-blocks-payload', payload: { kind: 'world-load',
          name: a[1], bytes: new Uint8Array(a[2]).buffer, own: a[3], uri: a[4] } }, '*'); }""", [i, title + '.cw', b, own, uri])
def run_private(pg, D):
    """Private worlds stage 3 (S3-1 to S3-8): a session on a private world (an at:space/... address). Sam's and Robin's
    hosts can open it, Ada's can't: her copy shows no title and no way in, Join rests ("This world is private"), "Sam
    saved ..." passes her by; added meanwhile, Join comes back. A trip into a private world Robin's host can open and
    Ada's can't: her warning names no title, and she stays behind, told why. session-info for the host; session-remove
    from the host takes a signed-in builder out (only the session's owner acts on it). The hello says together: 2."""
    tag = f'[{D} ms] '
    if not A.worlds: raise Exception('private needs --worlds')
    EXP = json.load(open(os.path.join(A.worlds, 'expected.json')))
    pg.goto(f'{URL}/test-room.html?copies=3&delay={D}&typed=9')   # all three signed in (Ada's name checks the remove-by-name rule)
    a, b, c = frames(pg)
    ok(tag + 'PV three copies in the room, playing alone', wait(lambda: all(ready_alone(f) for f in (a, b, c)), 90))
    ok(tag + 'PV every hello says the page keeps the gate (together: 2)',
       sorted(h['copy'] for h in pg.evaluate('roomHellos') if h['payload'].get('together') == 2)[:3] == [0, 1, 2], pg.evaluate('roomHellos'))
    time.sleep(1.5)
    pg.evaluate('(u) => { roomAccess[u] = [0, 1]; }', PRIV)
    world_load_uri(pg, 0, 'one-door.cw', True, PRIV, 'Secret Cove')
    ok(tag + 'PV Sam opens his private world', wait(lambda: block(a, 20, 13, 30) in (67, 68), 20))
    time.sleep(1)
    wait(lambda: a.evaluate('__blocksTogether.start()') or st(a)['status'] != 'alone', 10)
    ok(tag + 'PV Sam starts: the session is private (its address an at:space/... one)',
       wait(lambda: in_session(a), 40) and st(a)['session']['uri'] == PRIV and st(a)['session']['private'], st(a)['session'])
    ok(tag + "PV Sam's copy doesn't ask its host about his own world", not blocks_up(pg, 0, 'may-join'), blocks_up(pg, 0, 'may-join'))
    ok(tag + "PV session-info to Sam's host: in, the address, he started and leads, who's building",
       wait(lambda: (blocks_up(pg, 0, 'session-info') or [{}])[-1] == {'kind': 'session-info', 'in': True, 'uri': PRIV, 'starter': True, 'lead': True,
                                                                   'members': [{'name': 'Sam', 'signed': True, 'you': True}]}, 5),
       blocks_up(pg, 0, 'session-info')[-1:])
    ok(tag + "PV Robin's and Ada's copies ask their own hosts (may-join, the address)",
       wait(lambda: [m['uri'] for m in blocks_up(pg, 1, 'may-join')][:1] == [PRIV] and [m['uri'] for m in blocks_up(pg, 2, 'may-join')][:1] == [PRIV], 5 + D / 50),
       (blocks_up(pg, 1, 'may-join'), blocks_up(pg, 2, 'may-join')))
    ok(tag + "PV Ada (not added): \"Sam is building in a private world\", no title, no way in",
       wait(lambda: status(c, 1) == '&eSam is building in a private world' and status(c, 2) == '', 5), (status(c, 1), status(c, 2)))
    ok(tag + "PV and her yellow line names no title", wait(lambda: has_line(c, '&eSam started building together in a private world', 6), 3), chat_lines(c, 6))
    ok(tag + "PV Robin (added): the title once his host says yes",
       wait(lambda: status(b, 1) == '&eSam is building in Secret Cove' and status(b, 2).endswith('Join Sam'), 5), (status(b, 1), status(b, 2)))
    joined = c.evaluate('__blocksTogether.join()')
    c.evaluate('__blocksTogether.act(0)'); d = screen(c)
    ok(tag + 'PV Ada can\'t join: "This world is private", "Only people Sam added can join. Ask them to add you.", Join greyed',
       not joined and wait(lambda: (screen(c) or {}).get('line') == 'Only people Sam added can join. Ask them to add you.', 5) and screen(c)['title'] == 'This world is private'
       and screen(c)['off'][:1] == [1] and screen(c)['buttons'] == ['Join', 'Cancel'], screen(c))
    c.evaluate('__blocksTogether.act(3, 0)'); time.sleep(1 + D / 200)
    ok(tag + 'PV pressing the greyed Join does nothing', st(c)['status'] == 'alone' and len(st(a)['session']['members']) == 1, st(c)['status'])
    c.evaluate('__blocksTogether.act(4)')
    wait(lambda: b.evaluate('__blocksTogether.join()') or st(b)['status'] != 'alone', 10)
    ok(tag + 'PV Robin joins', wait(lambda: in_session(b), 60 + D / 10))
    ok(tag + "PV session-info: Robin's host hears he's in, not leading",
       wait(lambda: (blocks_up(pg, 1, 'session-info') or [{}])[-1].get('lead') is False and (blocks_up(pg, 1, 'session-info') or [{}])[-1].get('in') is True, 5),
       blocks_up(pg, 1, 'session-info')[-1:])
    # the owner saves in place: Robin hears, Ada (not building) hears nothing
    pg.evaluate('(u) => { roomRecorded = { uri: u, title: "Secret Cove", inPlace: true }; }', PRIV)
    a.evaluate('__blocksTogether.save()')
    ok(tag + 'PV Sam saves in place: Robin "Sam saved Secret Cove"', wait(lambda: has_line(b, '&eSam saved Secret Cove', 6), 10 + D / 50), chat_lines(b, 6))
    time.sleep(1 + D / 100)
    ok(tag + 'PV Ada, not building, hears nothing (no line, nothing to her host)',
       not any('saved' in l for l in plain_lines(c, 8)) and not blocks_up(pg, 2, 'session-saved'), (plain_lines(c, 8), blocks_up(pg, 2, 'session-saved')))
    # Ada added meanwhile: opening the Join screen asks again, and Join comes back
    pg.evaluate('(u) => { roomAccess[u] = [0, 1, 2]; }', PRIV)
    c.evaluate('__blocksTogether.act(0)')
    ok(tag + 'PV Ada added meanwhile: the Join screen asks again and offers Join',
       wait(lambda: (screen(c) or {}).get('title') == 'Join Sam in Secret Cove' and (screen(c) or {}).get('off', [1])[:1] != [1], 5 + D / 50), screen(c))
    c.evaluate('__blocksTogether.act(4)')
    wait(lambda: c.evaluate('__blocksTogether.join()') or st(c)['status'] != 'alone', 10)
    ok(tag + 'PV Ada joins', wait(lambda: in_session(c), 60 + D / 10) and len(st(a)['session']['members']) == 3)
    # a trip into another private world: Robin's host can open it, Ada's can't
    pg.evaluate('(a) => { roomAccess[a[0]] = [0, 1]; roomTrip = { uri: a[0], name: "Two Gates", arrive: { box: a[1].box, axis: a[1].axis } }; roomWorlds[a[0]] = "two-gates.cw"; }',
                [PRIV2, EXP['two-gates']['gateways'][0]])
    for f, x in ((b, 24.5), (c, 16.5)): f.evaluate(f'_Tile_TestMove({x}, 13, 36.5, 0, 0)')
    a.evaluate('_Tile_TestMove(20.5, 13, 36.5, 0, 0)'); time.sleep(0.5)
    walk_in(a, 20.5, 32.5, 30.5)
    ok(tag + 'PV the trip: Ada\'s warning names no title ("Sam is taking everyone to a private world in 5 s")',
       wait(lambda: has_line(c, '&eSam is taking everyone to a private world in 5 s', 6), 5 + D / 50), chat_lines(c, 6))
    ok(tag + "PV and Robin's names it (his host can open it)",
       wait(lambda: 'Sam is taking everyone to Two Gates in' in status(b, 100), 5), status(b, 100))
    ok(tag + 'PV Sam and Robin arrive in Two Gates',
       wait(lambda: all(in_session(f) and st(f)['session']['uri'] == PRIV2 for f in (a, b)) and block(a, 40, 13, 20) in (67, 68) and block(b, 40, 13, 20) in (67, 68), 30 + D / 20),
       [st(f)['session'] and st(f)['session']['uri'] for f in (a, b)])
    ok(tag + "PV Ada stays behind, told why, in the world she was in",
       wait(lambda: st(c)['status'] == 'alone' and has_line(c, "&eThe session went into a private world you weren't added to. You're building alone here now.", 8), 30 + D / 20)
       and wait(lambda: block(c, 20, 13, 30) in (67, 68), 10), (st(c)['status'], chat_lines(c, 8)))
    ok(tag + 'PV and afterwards her lines name no title', wait(lambda: status(c, 1) == '&eSam is building in a private world', 5), status(c, 1))
    # session-remove from the host: only the session's owner acts on it, and only for a signed-in name
    n0 = len(pg.evaluate('roomLog'))
    pg.evaluate('() => roomTell(1, { kind: "session-remove", name: "Sam" })'); time.sleep(1 + D / 100)
    ok(tag + "PV session-remove at Robin's copy (not leading) does nothing", not any(r['t'] == 'remove' for r in pg.evaluate('roomLog')[n0:]) and in_session(a))
    pg.evaluate('() => roomTell(0, { kind: "session-remove", name: "Robin" })')
    ok(tag + "PV session-remove at Sam's copy: Robin is out (\"You were removed from this session\")",
       wait(lambda: st(b)['status'] == 'alone' and has_line(b, '&eYou were removed from this session', 8), 10 + D / 50)
       and wait(lambda: len(st(a)['session']['members']) == 1, 5), (st(b)['status'], st(a)['session']['members']))

def run_address(pg, D):
    """S3-6, the session-address fix (Mandala's stage 3 finding): a session started on a world never saved learns its
    address when its owner first saves it; every copy takes it, Robin hears "Sam saved ...", and the gateway goes with it."""
    tag = f'[{D} ms] '
    if not A.worlds: raise Exception('address needs --worlds')
    pg.goto(f'{URL}/test-room.html?copies=2&delay={D}&typed=9')
    a, b = frames(pg)
    ok(tag + 'AD two copies in the room, playing alone', wait(lambda: ready_alone(a) and ready_alone(b), 60))
    time.sleep(1.5)
    world_load(pg, 0, 'one-door.cw', False)   # a world with no address (as a generated level)
    ok(tag + 'AD Sam opens a world never saved', wait(lambda: block(a, 20, 13, 30) in (67, 68), 20))
    time.sleep(1)
    wait(lambda: a.evaluate('__blocksTogether.start()') or st(a)['status'] != 'alone', 10)
    ok(tag + 'AD Sam starts: the session has no address', wait(lambda: in_session(a), 40) and st(a)['session']['uri'] is None, st(a)['session'])
    wait(lambda: b.evaluate('__blocksTogether.join()') or st(b)['status'] != 'alone', 10)
    ok(tag + 'AD Robin joins', wait(lambda: in_session(b), 60 + D / 10))
    new = 'at://did:plc:sam/cafe.thunderbird.blocks.world/fresh'
    pg.evaluate('(u) => { roomRecorded = { uri: u, title: "Fresh Cove", inPlace: false }; }', new)
    a.evaluate('__blocksTogether.save()')
    ok(tag + "AD Sam saves it (a new record): every copy's session takes its address",
       wait(lambda: st(a)['session']['uri'] == new and st(b)['session']['uri'] == new, 10 + D / 50), (st(a)['session']['uri'], st(b)['session']['uri']))
    ok(tag + 'AD Robin hears "Sam saved Fresh Cove"', wait(lambda: has_line(b, '&eSam saved Fresh Cove', 6), 5), chat_lines(b, 6))
    walk_in(a, 20.5, 32.5, 30.5)
    ok(tag + "AD Sam walks into the gateway: gateway-entered carries the session's new address",
       wait(lambda: any(m.get('session') and m.get('uri') == new for m in blocks_up(pg, 0, 'gateway-entered')), 5), blocks_up(pg, 0, 'gateway-entered'))
    # Robin's own save of the session's world (a credited copy) never becomes the session's address
    pg.evaluate('() => { roomRecorded = { uri: "at://did:plc:robin/cafe.thunderbird.blocks.world/mine", title: "Mine", inPlace: false }; }')
    b.evaluate('__blocksTogether.save()'); time.sleep(2 + D / 100)
    ok(tag + "AD Robin's copy doesn't change the session's address", st(a)['session']['uri'] == new and st(b)['session']['uri'] == new)

def run_cap(pg, D):
    tag = f'[{D} ms] '
    pg.goto(f'{URL}/test-room.html?copies=7&delay={D}&names=Sam,Robin,Ada,Kit,Lee,Max,Jo')
    fs = frames(pg)
    ok(tag + 'CAP seven copies load', wait(lambda: all(ready_alone(f) for f in fs), 240))
    time.sleep(2)
    wait(lambda: fs[0].evaluate('__blocksTogether.start()') or st(fs[0])['status'] != 'alone', 10)
    ok(tag + 'CAP Sam starts', wait(lambda: in_session(fs[0]), 60))
    for i in range(1, 6):
        wait(lambda: fs[i].evaluate('__blocksTogether.join()') or st(fs[i])['status'] != 'alone', 10)
        ok(tag + f'CAP copy {i + 1} joins', wait(lambda: in_session(fs[i]), 120), st(fs[i]))
    ok(tag + 'CAP six building', len(st(fs[0])['session']['members']) == 6)
    press(fs[6], -1); d = screen(fs[6]); press(fs[6], 4)
    ok(tag + 'CAP the seventh sees "This session is full (6 building)", Join greyed (BT8)', d and d['line'] == 'This session is full (6 building)' and d['off'][:1] == [1],
       (d, st(fs[6])['session']))
    w = st(fs[0])['session']['w']
    fs[6].evaluate(f'__blocksTogether.rawSend({{ t: "join", w: {w}, who: "Jo", b: 1 }})')
    time.sleep(2 + 3 * D / 1000)
    ok(tag + 'CAP a seventh join sent anyway is ignored by every copy', all(len(st(f)['session']['members']) == 6 for f in fs[:6]) and st(fs[6])['status'] == 'alone',
       [len(st(f)['session']['members']) for f in fs[:6]])
    ok(tag + 'CAP movement steps down: one update every 400 ms with six', st(fs[0])['moveMs'] == 400, st(fs[0])['moveMs'])
    # every copy moving all the time (a step every 50 ms, inside each page), for 6 s
    for i in range(6):
        fs[i].evaluate(f'''window.__walk = setInterval(function () {{ var k = (window.__wk = (window.__wk || 0) + 1);
            _Tile_TestMove({10.5 + i * 3} + (k % 2), 70, 100.5 + (k % 40) * 0.25, 90, 0); }}, 50)''')
    time.sleep(1)
    log0 = len(pg.evaluate('roomLog')); t0 = time.time()
    time.sleep(6)
    secs = time.time() - t0
    for i in range(6): fs[i].evaluate('clearInterval(window.__walk)')
    moves = [r for r in pg.evaluate('roomLog')[log0:] if r['t'] == 'm']
    per = len(moves) / secs / 6
    ok(tag + "CAP six moving: about 2.5 updates a second each (at most 3.2), the room's budget clear", per <= 3.2 and pg.evaluate('roomLimits.length') == 0,
       (round(per, 2), pg.evaluate('roomLimits')))
    print(f'    {tag}movement with six: {per:.2f} a second each, {len(moves) / secs:.1f} in all')

def three_in_session(pg, D, world):   # Sam starts in `world`, Robin and Ada (typed) join: the three in one session
    pg.goto(f'{URL}/test-room.html?copies=3&delay={D}&typed=3')
    a, b, c = frames(pg)
    if not wait(lambda: ready_alone(a) and ready_alone(b) and ready_alone(c), 90): raise Exception('three copies not ready')
    time.sleep(1.5)
    world_load(pg, 0, world, True)
    wait(lambda: block(a, 20, 13, 30) in (67, 68), 20); time.sleep(1)
    wait(lambda: a.evaluate('__blocksTogether.start()') or st(a)['status'] != 'alone', 10)
    if not wait(lambda: in_session(a), 30): raise Exception('Sam not in a session')
    for f in (b, c):
        wait(lambda: f.evaluate('__blocksTogether.join()') or st(f)['status'] != 'alone', 10)
        if not wait(lambda: in_session(f), 60): raise Exception('a join failed')
        time.sleep(1)
    return a, b, c

def run_spread(pg, D):
    # MT7: after the session's gateway trip the three stand apart on the arrival side, facing away from the gateway
    tag = f'[{D} ms] '
    if not A.worlds: raise Exception('spread needs --worlds')
    EXP = json.load(open(os.path.join(A.worlds, 'expected.json')))
    a, b, c = three_in_session(pg, D, 'one-door.cw')
    ok(tag + 'SP three in one session (Sam leading)', st(a)['session']['owner'] == st(a)['you'] and len(st(a)['session']['members']) == 3, st(a)['session'])
    g1 = EXP['two-gates']['gateways'][0]
    pg.evaluate('(g) => { roomTrip = { uri: "at://test/two-gates", name: "Two gates", arrive: { box: g.box, axis: g.axis } }; roomWorlds["at://test/two-gates"] = "two-gates.cw"; }', g1)
    for f, x in ((b, 24.5), (c, 16.5)): f.evaluate(f'_Tile_TestMove({x}, 13, 36.5, 0, 0)')
    a.evaluate('_Tile_TestMove(20.5, 13, 36.5, 0, 0)'); time.sleep(0.5)
    walk_in(a, 20.5, 32.5, 30.5)
    ok(tag + 'SP the trip: all three arrive in Two gates', wait(lambda: all(in_session(f) and st(f)['session']['name'] == 'Two gates' for f in (a, b, c))
       and all(block(f, 40, 13, 20) in (67, 68) for f in (a, b, c)), 40 + D / 20), [st(f)['session']['name'] for f in (a, b, c)])
    time.sleep(2 + D / 250)
    P = [player(f) for f in (a, b, c)]
    box, axis, arr = g1['box'], g1['axis'], g1['arrive']['pos']
    O = 2 if axis == 'we' else 0          # out of the gateway: z for a west-east gateway, x for a north-south one
    inside = lambda p: all(box['min'][k] - 0.3 <= p[k] <= box['max'][k] + 1.3 for k in (0, 2))
    side = lambda p: -1 if p[O] < box['min'][O] else 1 if p[O] > box['max'][O] + 1 else 0
    ok(tag + 'SP Sam (leading) stands one step out of the gateway, where the game put him', math.hypot(P[0][0] - arr[0], P[0][2] - arr[2]) < 0.75, (P[0], arr))
    pairs = [(i, j, math.hypot(P[i][0] - P[j][0], P[i][2] - P[j][2])) for i in range(3) for j in range(i + 1, 3)]
    ok(tag + 'SP nobody stands on anyone: every two at least about 1.5 blocks apart', all(d >= 1.4 for _, _, d in pairs), [(i, j, round(d, 2)) for i, j, d in pairs])
    ok(tag + "SP nobody inside the gateway's glass or through to its far side: all three on Sam's side",
       not any(inside(p) for p in P) and len(set(side(p) for p in P)) == 1 and side(P[0]) != 0, [(p[0], p[2], side(p)) for p in P])
    away = arr[3] if len(arr) > 3 else None
    def yaw_diff(y1, y2): return abs(((y1 - y2) + 180) % 360 - 180)
    ok(tag + 'SP Robin and Ada face away from the gateway, as Sam does', all(yaw_diff(p[3], P[0][3]) < 20 for p in P[1:]), [round(p[3]) for p in P])
    ok(tag + 'SP each stands on the ground (feet at the gateway\'s lowest y, give or take one)', all(abs(p[1] - box['min'][1]) <= 1.2 for p in P), [p[1] for p in P])
    ok(tag + 'SP the three games and servers hold the same world', wait(lambda: same([a, b, c])[0], 10), same([a, b, c])[1])
    pg.screenshot(path=f'{A.out}-spread-{D}ms.png')

def run_lead(pg, D):
    # MT7: a yellow line in every copy in the session when the lead moves, and when the starter comes back
    tag = f'[{D} ms] '
    if not A.worlds: raise Exception('lead needs --worlds')
    a, b, c = three_in_session(pg, D, 'one-door.cw')
    lead_lines = lambda f: [l for l in chat_lines(f, 8) if 'lead' in l]
    ok(tag + 'LD joining changes nobody\'s lead: no line yet', not any(lead_lines(f) for f in (a, b, c)), [lead_lines(f) for f in (a, b, c)])
    a.evaluate('__blocksTogether.leave()')
    ok(tag + 'LD Sam (the starter) leaves: Robin, in longest, leads; his game says "You lead the session now"',
       wait(lambda: has_line(b, '&eYou lead the session now'), 5 + D / 50), chat_lines(b))
    ok(tag + 'LD and Ada\'s "Robin leads the session now"', wait(lambda: has_line(c, '&eRobin leads the session now'), 5 + D / 50), chat_lines(c))
    ok(tag + 'LD the leader in every copy is Robin', st(b)['session']['owner'] == st(b)['you'] == st(c)['session']['owner'])
    wait(lambda: a.evaluate('__blocksTogether.join()') or st(a)['status'] != 'alone', 10)
    ok(tag + 'LD Sam rejoins', wait(lambda: in_session(a), 60), st(a))
    ok(tag + 'LD Robin and Ada: "Sam leads the session again"', wait(lambda: has_line(b, '&eSam leads the session again') and has_line(c, '&eSam leads the session again'), 5 + D / 50),
       (chat_lines(b), chat_lines(c)))
    ok(tag + 'LD Sam: "You came back to one-door and lead the session again"', wait(lambda: has_line(a, '&eYou came back to one-door and lead the session again'), 5), chat_lines(a))
    ok(tag + 'LD Sam leads in every copy again', all(st(f)['session']['owner'] == st(a)['you'] for f in (a, b, c)))
    c.evaluate('__blocksTogether.leave()'); time.sleep(1.5 + 2 * D / 1000)
    ok(tag + 'LD someone else leaving changes no lead: no new line', sum('lead' in l for l in chat_lines(b, 8)) == 2, chat_lines(b, 8))
    pg.screenshot(path=f'{A.out}-lead-{D}ms.png')

RECIPE = {'generator': 'mandala', 'version': 1, 'seed': 4417, 'choices': {'family': 'garden', 'points': 8, 'palette': 'jade'}}
STAND_IN = """(r) => { window.__entered = 0; window.__left = []; window.togetherPage = { recipe: function () { return r; },
    entering: function () { window.__entered++; }, left: function (x) { window.__left.push(x); } }; }"""
def run_recipe(pg, D):
    # MT4, with a stand-in for Mandala's togetherPage (a page without one keeps building together as before)
    tag = f'[{D} ms] '
    if not A.worlds: raise Exception('recipe needs --worlds')
    EXP = json.load(open(os.path.join(A.worlds, 'expected.json')))
    pg.goto(f'{URL}/test-room.html?copies=2&delay={D}')
    a, b = frames(pg)
    if not wait(lambda: ready_alone(a) and ready_alone(b), 60): raise Exception('copies not ready')
    time.sleep(1.5)
    world_load(pg, 0, 'one-door.cw', True); wait(lambda: block(a, 20, 13, 30) in (67, 68), 20); time.sleep(1)
    for f in (a, b): f.evaluate(STAND_IN, RECIPE)
    wait(lambda: a.evaluate('__blocksTogether.start()') or st(a)['status'] != 'alone', 10)
    ok(tag + 'RC Sam starts: his page is told before the game goes in (entering)', wait(lambda: in_session(a), 30) and a.evaluate('window.__entered') == 1)
    ok(tag + "RC start carried the starter's recipe: the session holds it", st(a)['session']['recipe'] == RECIPE, st(a)['session'].get('recipe'))
    wait(lambda: b.evaluate('__blocksTogether.join()') or st(b)['status'] != 'alone', 10)
    ok(tag + "RC Robin joins; his copy knows the session's recipe too", wait(lambda: in_session(b), 40) and st(b)['session']['recipe'] == RECIPE,
       st(b)['session'].get('recipe'))
    pg.evaluate('addCopy()'); c = frames(pg)[2]
    ok(tag + "RC Ada arrives in the room later: the copies' \"here\" tells her the recipe too",
       wait(lambda: ready_alone(c) and (st(c)['session'] or {}).get('recipe') == RECIPE, 60 + D / 20), st(c)['session'] if ready_alone(c) else None)
    b.evaluate('__blocksTogether.leave()')
    ok(tag + 'RC Robin leaves: his page hears the recipe of the world he keeps (left)', wait(lambda: b.evaluate('window.__left') == [RECIPE], 10), b.evaluate('window.__left'))
    g1 = EXP['two-gates']['gateways'][0]
    pg.evaluate('(g) => { roomTrip = { uri: "at://test/two-gates", name: "Two gates", arrive: { box: g.box, axis: g.axis } }; roomWorlds["at://test/two-gates"] = "two-gates.cw"; }', g1)
    a.evaluate('_Tile_TestMove(20.5, 13, 36.5, 0, 0)'); time.sleep(0.5)
    walk_in(a, 20.5, 32.5, 30.5)
    ok(tag + "RC after a gateway trip the session has no recipe (the next world's record keeps its own)",
       wait(lambda: st(a)['session']['name'] == 'Two gates' and in_session(a) and st(a)['session']['recipe'] is None, 30 + D / 20), st(a)['session'])

START = {'generator': 'mandala', 'version': 1, 'seed': 4422, 'choices': {'family': 'rivers', 'points': 8, 'palette': 'desert'}}
if DANGO: START = {'generator': 'dango', 'version': 1, 'seed': 64, 'choices': {'land': 'meadow', 'colour': 'dango'}}
def roll(f, i): return f.evaluate(f'Module._Tile_TestRoll({i})')   # 0 view from above, 1 screen (1 start, 2 New world, 4 above)
def walked_in(f):   # off the start, playing the starting world (Walk in)
    f.evaluate('Module.tileRoll.walkIn()')
    return wait(lambda: roll(f, 0) == 0 and roll(f, 1) == 0, 10)
def gclick(pg, f, dx, dy, wait_s=0.8):
    # a click on the game, dx, dy in the menus' layout units from the box's middle (the test room's 640 x 360 copies:
    # one layout unit a CSS pixel, as the canvas is 640 x 360 at density 1)
    box = f.frame_element().bounding_box()
    sc = f.evaluate('window.__tileCanvasScale()')
    x, y = box['x'] + box['width'] / 2 + dx / sc, box['y'] + box['height'] / 2 + dy / sc
    pg.mouse.move(x, y); time.sleep(0.15); pg.mouse.click(x, y); time.sleep(wait_s)
def escape(pg, f):
    f.evaluate("document.getElementById('canvas').focus()"); pg.keyboard.press('Escape'); time.sleep(0.8)
# where the pause menu draws them in a box under 440 high (Menus.c: rows 45 apart from -112): the six at -112, -67,
# -22; New world and View from above at (-160, 23) and (160, 23); Build together at (0, 68); Back to game at the foot
P_NEW, P_ABOVE, P_TOG = (-160, 23), (160, 23), (0, 68)
T_TOG = (0, -25)   # the touch "..." screen in a room: Chat and Fog, the wide button, Controls, Main menu

def run_mandala(pg, D):
    """Mandala Blocks' round, stage 2 (MT2, MT3): the pause menu in a room, New world greyed in a session, View from
    above for one player alone, the touch "..." screen's button."""
    tag = f'[{D} ms] '
    pg.goto(f'{URL}/test-room.html?copies=2&delay={D}')
    a, b = frames(pg)
    ok(tag + 'MD two copies of Mandala Blocks in the room, on the start (the view from above)',
       wait(lambda: ready_alone(a) and ready_alone(b), 60) and roll(a, 1) == 1 and roll(b, 1) == 1, (roll(a, 1), roll(b, 1)))
    time.sleep(1.5)
    ok(tag + 'MD Sam walks in (the starting world, its recipe)', walked_in(a) and a.evaluate('Module.tileRoll.state().recipe') == START)
    ok(tag + 'MD in a room the pause menu has "Build together..." (MT2)', label(a) == 'Build together...', label(a))
    ok(tag + 'MD alone, New world is not resting', a.evaluate('Module.tileRoll.blocked()') == 0)
    a.evaluate('_Tile_TestShowMenu(0)'); time.sleep(0.8)
    pg.screenshot(path=f'{A.out}-mandala-pause-room-{D}ms.png')
    gclick(pg, a, *P_TOG)
    ok(tag + 'MD the wide button under the New world row opens Build together', screen_open(a) and screen(a)['title'].startswith('Build together in '), screen(a))
    a.evaluate('_Tile_TestTogetherScreen(1)'); time.sleep(0.5)
    a.evaluate('_Tile_TestShowMenu(0)'); time.sleep(0.8)
    gclick(pg, a, *P_NEW)
    ok(tag + 'MD alone in a room, New world... opens the New world screen', roll(a, 1) == 2, roll(a, 1))
    escape(pg, a)
    ok(tag + 'MD ...and Back (Escape) returns to the game', roll(a, 1) == 0 and roll(a, 0) == 0, (roll(a, 1), roll(a, 0)))
    a.evaluate('_Tile_TestShowMenu(0)'); time.sleep(0.8)
    gclick(pg, a, *P_ABOVE)
    ok(tag + 'MD View from above... opens the view from above', roll(a, 0) == 1 and roll(a, 1) == 4, (roll(a, 0), roll(a, 1)))
    escape(pg, a)
    ok(tag + 'MD ...and Escape walks back in', wait(lambda: roll(a, 0) == 0 and roll(a, 1) == 0, 8 if DANGO else 0.1))
    # Sam starts; Robin joins from the start screen (entering closes it)
    wait(lambda: a.evaluate('__blocksTogether.start()') or st(a)['status'] != 'alone', 10)
    ok(tag + 'MD Sam starts building together', wait(lambda: in_session(a), 30), st(a))
    wait(lambda: b.evaluate('__blocksTogether.join()') or st(b)['status'] != 'alone', 10)
    ok(tag + "MD Robin joins from the start: the start and the view from above close as his game goes in",
       wait(lambda: in_session(b), 60) and roll(b, 0) == 0 and roll(b, 1) == 0, (roll(b, 0), roll(b, 1)))
    time.sleep(1)
    ok(tag + 'MD in a session New world rests (Module.tileRoll.blocked() is 1 in both copies, MT3)',
       a.evaluate('Module.tileRoll.blocked()') == 1 and b.evaluate('Module.tileRoll.blocked()') == 1)
    ok(tag + 'MD the button reads "Building together..."', label(a) == 'Building together...', label(a))
    a.evaluate('_Tile_TestShowMenu(0)'); time.sleep(0.8)
    pg.screenshot(path=f'{A.out}-mandala-pause-session-{D}ms.png')
    gclick(pg, a, *P_NEW)
    ok(tag + 'MD in a session, a click on the greyed New world... does nothing: the pause menu stays, no New world screen',
       roll(a, 1) == 0 and a.evaluate('_Tile_TestMenu(0)') == 1 and in_session(a), (roll(a, 1), a.evaluate('_Tile_TestMenu(0)')))
    a.evaluate('Module.tileRoll.enter()'); time.sleep(0.5)
    ok(tag + "MD the page refuses New world in a session too (Module.tileRoll.enter())", roll(a, 1) == 0 and in_session(a))
    stood = player(a)
    gclick(pg, a, *P_ABOVE)
    ok(tag + 'MD in a session, View from above... still opens, for Sam alone', roll(a, 0) == 1 and roll(a, 1) == 4 and roll(b, 0) == 0 and in_session(a),
       (roll(a, 0), roll(a, 1), roll(b, 0)))
    place(b, [[30, 14, 30, 41]])
    ok(tag + "MD Robin builds on while Sam looks from above; Sam's game has the block", wait(lambda: block(a, 30, 14, 30) == 41, 10 + D / 50), block(a, 30, 14, 30))
    escape(pg, a)
    wait(lambda: roll(a, 0) == 0, 8 if DANGO else 0.1)
    ok(tag + 'MD Escape: Sam back in the session where he stood', roll(a, 0) == 0 and in_session(a) and
       all(abs(x - y) < 0.3 for x, y in zip(player(a)[:3], stood[:3])), (stood, player(a)))
    a.evaluate('_Tile_TestShowMenu(0)'); time.sleep(0.8)
    gclick(pg, a, *P_TOG)
    ok(tag + 'MD in a session the wide button opens the session screen', screen_open(a), screen(a))
    a.evaluate('_Tile_TestTogetherScreen(1)'); time.sleep(0.5)
    b.evaluate('_Tile_TestShowMenu(1)'); time.sleep(0.8)
    pg.screenshot(path=f'{A.out}-mandala-touch-more-{D}ms.png')
    gclick(pg, b, *T_TOG)
    ok(tag + 'MD the touch "..." screen has the same button, between Chat and Fog and Controls (MT2)', screen_open(b), screen(b))
    b.evaluate('_Tile_TestTogetherScreen(1)'); time.sleep(0.5)
    a.evaluate('__blocksTogether.leave()')
    ok(tag + 'MD Sam leaves: New world no longer rests', wait(lambda: st(a)['status'] == 'alone' and a.evaluate('Module.tileRoll.blocked()') == 0, 10))
    time.sleep(1)
    a.evaluate('_Tile_TestShowMenu(0)'); time.sleep(0.8)
    gclick(pg, a, *P_NEW)
    ok(tag + 'MD ...and New world... opens again', roll(a, 1) == 2, roll(a, 1))
    escape(pg, a)

def run_recipe_own(pg, D):
    """MT4 with Mandala's own togetherPage: the starting world's recipe goes with the session, to a joiner and a late
    arrival, is kept by a player leaving, and goes up in world-saved from the session."""
    tag = f'[{D} ms] '
    pg.goto(f'{URL}/test-room.html?copies=2&delay={D}')
    a, b = frames(pg)
    if not wait(lambda: ready_alone(a) and ready_alone(b), 60): raise Exception('copies not ready')
    time.sleep(1.5)
    ok(tag + 'RO Sam walks in to the starting world: Rivers, 8 points, Desert stone, seed 4422', walked_in(a) and a.evaluate('Module.tileRoll.state().recipe') == START,
       a.evaluate('Module.tileRoll.state().recipe'))
    wait(lambda: a.evaluate('__blocksTogether.start()') or st(a)['status'] != 'alone', 10)
    ok(tag + "RO Sam starts: the session holds his world's recipe", wait(lambda: in_session(a), 30) and st(a)['session']['recipe'] == START, st(a)['session'].get('recipe'))
    wait(lambda: b.evaluate('__blocksTogether.join()') or st(b)['status'] != 'alone', 10)
    ok(tag + "RO Robin joins from the start; his copy knows the recipe", wait(lambda: in_session(b), 60) and st(b)['session']['recipe'] == START,
       st(b)['session'].get('recipe'))
    pg.evaluate('addCopy()'); c = frames(pg)[2]
    ok(tag + "RO Ada arrives in the room later: \"here\" tells her the recipe too",
       wait(lambda: ready_alone(c) and (st(c)['session'] or {}).get('recipe') == START, 60 + D / 20), st(c)['session'] if ready_alone(c) else None)
    a.evaluate('__blocksTogether.save()')
    ok(tag + "RO Sam's save in the session: world-saved carries the recipe", wait(lambda: any(m.get('recipe') == START for m in blocks_up(pg, 0, 'world-saved')), 10),
       [m.get('recipe') for m in blocks_up(pg, 0, 'world-saved')])
    b.evaluate('__blocksTogether.leave()')
    ok(tag + "RO Robin leaves: the world he keeps has the session's recipe", wait(lambda: st(b)['status'] == 'alone' and b.evaluate('Module.tileRoll.state().recipe') == START, 15),
       b.evaluate('Module.tileRoll.state().recipe'))
    b.evaluate('_Tile_SaveWorld()')   # alone again: the game's own save (Save level), not the session's
    ok(tag + "RO ...and his own save afterwards (Save level, alone) carries it", wait(lambda: any(m.get('recipe') == START for m in blocks_up(pg, 1, 'world-saved')), 10),
       [m.get('recipe') for m in blocks_up(pg, 1, 'world-saved')])

with sync_playwright() as p:
    br = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader'])
    runs = [('1', run, d) for d in A.delays.split(',')] + [('2', run2, d) for d in A.delays.split(',')] + \
           [('3', run3, d) for d in A.delays.split(',')] + \
           [('spread', run_spread, d) for d in A.delays.split(',')] + [('lead', run_lead, d) for d in A.delays.split(',')] + \
           [('recipe', run_recipe_own if MANDALA else run_recipe, d) for d in A.delays.split(',')] + \
           ([('mandala', run_mandala, d) for d in A.delays.split(',')] if MANDALA else []) + \
           [('private', run_private, d) for d in A.delays.split(',')] + [('address', run_address, d) for d in A.delays.split(',')] + \
           [('cap', run_cap, d) for d in A.cap_delays.split(',')]
    for part, fn, D in runs:
        if part not in PARTS: continue
        D = int(D)
        pg = br.new_page(viewport={'width': 1400, 'height': 900} if part != 'cap' else {'width': 1400, 'height': 1700})
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        try: fn(pg, D)
        except Exception as e: ok(f'[{D} ms] {part}: the run finished', False, repr(e)[:300])
        pg.screenshot(path=f'{A.out}-{part}-{D}ms.png')
        # the test room's frames don't allow pointer lock: a real click that closes a menu asks for it (Raku's frames allow it)
        errors = [e for e in errors if 'allow-pointer-lock' not in e]
        ok(f'[{D} ms] {part}: no errors on the page', not errors, errors[:3])
        pg.close()
    if A.worlds:
        # a world without our blocks (portal_worlds' edge.cw) gets the torch and the panes; one that has them keeps its own
        pg = br.new_page(); pg.goto(f'{URL}/test-room.html?copies=1')
        f = frames(pg)[0]
        wait(lambda: ready_alone(f), 60)
        import base64
        def facts(path):
            b64 = base64.b64encode(open(path, 'rb').read()).decode()
            return f.evaluate('(b) => __blocksTogether.worldFacts(Uint8Array.from(atob(b), function (c) { return c.charCodeAt(0); }))', b64)
        fe = facts(os.path.join(A.worlds, 'edge.cw'))
        ok('a world without our blocks gets the torch and both panes', {k: fe['defs'].get(k) for k in ('66', '67', '68')} ==
           {'66': 'Torch', '67': 'Portal pane-NS', '68': 'Portal pane-WE'}, fe['defs'])
        sm = os.path.join(A.tile, 'static', 'soria-moria.cw.bin')
        if not os.path.exists(sm): sm = os.path.join(HERE, '..', 'tiles', 'thunderbird', 'static', 'soria-moria.cw.bin')   # Mandala ships none
        tmp = tempfile.mktemp(suffix='.cw'); open(tmp, 'wb').write(open(sm, 'rb').read()[8:])
        fs = facts(tmp)
        ok("Soria Moria's own colours are read (sky #4f6b9c)", fs['colours'][0] == [0x4f, 0x6b, 0x9c], fs['colours'])
        rt = f.evaluate('(b) => __blocksTogether.nbtRoundTrip(Uint8Array.from(atob(b), function (c) { return c.charCodeAt(0); }))',
                        base64.b64encode(open(tmp, 'rb').read()).decode())
        ok('a world file read and written back is the same, byte for byte', rt)
        ok('SHA-256 as the standard says', f.evaluate('__blocksTogether.sha256(new TextEncoder().encode("abc"))') ==
           'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')
        pg.close()
    br.close()
SRV.shutdown()
print(f'{sum(results)} of {len(results)} passed')
sys.exit(0 if all(results) else 1)
