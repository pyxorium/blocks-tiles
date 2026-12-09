"""Thunderbird Blocks, building together (stage 1): copies of the tile in a test room build in one world.

Usage: python3 -I check_together.py TILE_DIR OUT_PREFIX [--overlay DIR] [--delays 0,50,100,200] [--break NAME]
                                    [--worlds WORLDS_DIR]
  TILE_DIR   a tile folder built with the CC_TILE_TOGETHER game (make_tile.py, or version 7's files with the new
             ClassiCube.js, static/ClassiCube.wasm.bin, tile-host.js and index.html in --overlay)
  --delays   the test room's delay per hop (ms), one full run each (Pong's P19: copy 1 plays the room's host)
  --break    run once on deliberately broken code (see BREAKS) and expect the check to fail
  --worlds   portal_worlds.py's folder: its edge.cw (no block definitions) checks that a world without our blocks gets them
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
ap.add_argument('--worlds')
A = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOM = os.path.join(HERE, 'page', 'test-room.html')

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
    'move-pace': ('tile-host.js', "server.posChanged && t - lastMoveAt >= MOVE_MS", "server.posChanged"),
    # our blocks not added to a world that lacks them
    'no-our-blocks': ('tile-host.js', "if (!this.defs[66]) this.defs[66] = OUR_LIGHT;", ""),
    # the test room's delay knob doing nothing
    'no-delay': ('room', "function hop(c) { return c.i === 0 ? 0 : delay; }", "function hop(c) { return 0; }"),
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
    return serve_room.start(A.tile, overlay, room=room)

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
        for k in range(6):
            place(a, [[70 + k, 92, 70, 20]]); place(b, [[70 + k, 92, 72, 20]]); time.sleep(0.4 + 2 * D / 1000)
        wait(lambda: settled([a, b]), 10)
        ra, rb = st(a)['stats']['rtt'][na:], st(b)['stats']['rtt'][nb:]
        extra = statistics.median(rb) - statistics.median(ra) if ra and rb else 0
        ok(tag + "a guest's round trip is two hops longer than the host's", extra >= 2 * D * 0.6, (ra, rb))
        print(f'    {tag}round trips: host {statistics.median(ra):.0f} ms, guest {statistics.median(rb):.0f} ms')

    # blocks both ways
    place(a, [[10 + i, 90, 10, 20] for i in range(10)])
    ok(tag + "Sam's blocks appear in Robin's game", wait(lambda: all(block(b, 10 + i, 90, 10) == 20 for i in range(10)), 5 + D / 50))
    place(b, [[10 + i, 90, 12, 21 + i] for i in range(10)])
    ok(tag + "Robin's blocks appear in Sam's game", wait(lambda: all(block(a, 10 + i, 90, 12) == 21 + i for i in range(10)), 5 + D / 50))
    place(a, [[10, 90, 12, 0]])
    ok(tag + "Sam breaks one of Robin's: gone in Robin's game too", wait(lambda: block(b, 10, 90, 12) == 0, 5 + D / 50))
    # the same block changed by both at once: every copy settles on the order's answer
    for k in range(5):
        x = 40 + k
        pg.evaluate(f'''(function () {{ var f = document.querySelectorAll('#copies iframe');
            f[0].contentWindow._Tile_TestPlace({x}, 90, 40, 41); f[1].contentWindow._Tile_TestPlace({x}, 90, 40, 42); }})()''')
        time.sleep(0.05)
    wait(lambda: settled([a, b]), 10 + D / 25)
    time.sleep(0.5 + 3 * D / 1000)
    s = same([a, b])
    ok(tag + 'the same block changed by both at once: both games and both servers agree', s[0] and settled([a, b]), s[1])
    ok(tag + 'and they agree on the order\'s answer', [block(a, 40 + k, 90, 40) for k in range(5)] == [block(b, 40 + k, 90, 40) for k in range(5)])

    # movement
    ea = eid_of(b, rid['a'])
    ok(tag + "Robin's game shows Sam's Builder", ea is not None and wait(lambda: next(o for o in st(b)['others'] if o['id'] == rid['a'])['inGame'], 10 + D / 50), st(b)['others'])
    log0 = pg.evaluate('roomLog.length')
    t0 = time.time()
    for k in range(20):
        a.evaluate(f'_Tile_TestMove({100.5 + k * 0.5}, 70, 100.5, 90, 0)'); time.sleep(0.1)
    secs = time.time() - t0
    near = lambda: abs(other(b, ea)[0] - 110.0) < 0.6 and abs(other(b, ea)[2] - 100.5) < 0.6
    ok(tag + "Sam's Builder moves in Robin's game and arrives where Sam is", wait(near, 3 + D / 100), other(b, ea))
    moves = [r for r in pg.evaluate('roomLog')[log0:] if r['t'] == 'm' and r['from'] == rid['a']]
    ok(tag + 'movement thinned to about 5 a second', len(moves) <= secs * 5 + 2 and len(moves) >= 3, f'{len(moves)} in {secs:.1f} s')

    # chat
    a.evaluate('(function (t) { var n = t.length * 4 + 1, p = _malloc(n); stringToUTF8(t, p, n); _Tile_TestSay(p); _free(p); })', 'Hello from Sam')
    ok(tag + "Sam's chat line reaches Robin, with Sam's name", wait(lambda: any('Sam: Hello from Sam' in l for l in chat_lines(b)), 5 + D / 50), chat_lines(b))
    ok(tag + 'and comes back to Sam in the order', wait(lambda: any('Sam: Hello from Sam' in l for l in chat_lines(a)), 5 + D / 50), chat_lines(a))

    # a big change: more than one message's worth
    place(a, [[x, 80, 50 + z, 45] for x in range(150) for z in range(10)])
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
    a.evaluate('''window.__keepBuilding = setInterval(function () { var k = (window.__kb = (window.__kb || 0) + 1);
        _Tile_TestPlace(20 + (k % 60), 85, 20 + Math.floor(k / 60), 1 + (k % 40)); }, 60)''')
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
    cells = [(10 + i, 90, 10) for i in range(10)] + [(10 + i, 90, 12) for i in range(10)] + [(40 + k, 90, 40) for k in range(5)] + \
            [(x, 80, 50 + z) for x in range(0, 150, 7) for z in range(0, 10, 3)] + [(20 + k % 60, 85, 20 + k // 60) for k in range(1, 40)]
    look = lambda f: f.evaluate('(c) => c.map(function (p) { return _Tile_TestGetBlock(p[0], p[1], p[2]); })', cells)
    ok(tag + "and keeps the session's world as it stood (everything built is there)", wait(lambda: look(b) == look(a) and b.evaluate('_Tile_TestWorldSum()') != 0, 10))
    ok(tag + "Robin's Builder is gone from Sam's game", wait(lambda: other(a, eb)[0] != other(a, eb)[0], 5 + D / 50), other(a, eb))
    pg.evaluate('leaveRoom(2)')
    ok(tag + "Ada leaves the room: her Builder is gone from Sam's game", wait(lambda: other(a, ec)[0] != other(a, ec)[0], 5 + D / 50), other(a, ec))
    place(a, [[60, 90, 60, 49]])
    ok(tag + 'Sam builds on alone in the session', wait(lambda: block(a, 60, 90, 60) == 49 and settled([a]), 5 + D / 50))

with sync_playwright() as p:
    br = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader'])
    for D in [int(x) for x in A.delays.split(',')]:
        pg = br.new_page(viewport={'width': 1400, 'height': 900})
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        try: run(pg, D)
        except Exception as e: ok(f'[{D} ms] the run finished', False, repr(e)[:300])
        pg.screenshot(path=f'{A.out}-{D}ms.png')
        ok(f'[{D} ms] no errors on the page', not errors, errors[:3])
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
