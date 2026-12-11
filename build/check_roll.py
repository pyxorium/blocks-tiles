"""Mandala Blocks, stage 3: checks the start, the "New world" screen and world-saved's recipe, through a test host on
another origin (build/page/test-host.html), in Chromium.

Usage: python3 -I check_roll.py TILE_DIR TEST_HOST_HTML EXPECTED_V1_JSON OUT_PREFIX
  - the tile: the Mandala pack first (static/packs/mandala.zip.bin, then Storybook and Winter), the generator as
    mandala-gen.js, no Soria Moria; within Robin's limits; the page's generator gives every recorded version 1 world
    byte for byte (EXPECTED_V1_JSON, mandala/test/expected-v1.json) in this browser
  - the start (no host world): the starting mandala (Rivers, 8 points, Desert stone, seed 4422) is the world in the
    game, byte for byte; the view from above and the start screen; the clouds lifted; the recipe in the start's line;
    the Mandala pack in use and listed first
  - Walk in: the view from above gone, the player on dry ground just inside the ring on the arm nearest the south,
    facing the centre (spot B, S3-4), the world's own clouds back
  - "New world..." in the pause menu: the screen, the view from above, the world kept; a choice cycles on a click and
    back on a right click, and with the arrow keys; Points only offers the family's counts; Roll changes only the seed;
    the Seed line becomes a typed box: a number and Enter roll it, Esc leaves it
  - Back: the world the player was in, with a block placed before, the player where they stood, unsaved changes kept;
    from the start, Back returns to the start
  - Walk in a rolled world, build, save: world-saved carries its recipe (MB5's shape), still after building
  - a host's world (world-load) closes the screens and has no recipe; a host's world in the welcome opens without the
    start
  - one roll's time in this browser (MB10: the Android is timed by hand)
  - round 2, grabbing the view: a mouse drag on empty space turns and tilts it (the tilt held between 25 and 80
    degrees), the slow turn stops while held and comes back a few seconds after; the wheel zooms (no nearer than a
    quarter); a new roll keeps the angle and zoom; a press on a button is still the button's; by touch: one finger
    turns, two pinch (and never turn), and when one of two lifts the other carries on without a jump; a controller's
    right stick turns and its triggers zoom (LT out, RT in); since building together's round (MT7) a gentle push turns
    about 45 degrees a second (version 2's about 72)
  - round 2's fixes (owner's tests, Dec 9): looking straight down (90 degrees) the ring is a true circle, its middle 3%
    of the box above the box's middle (between the recipe line and the buttons); the arrow keys and a controller's D-pad
    and left stick move left and right between buttons side by side (the start, Roll and Walk in, the pause menu's new
    row); the pause menu steps down from the six into the new row
  - round 2, "View from above..." in the pause menu: the world as it is, from above; Walk in or Escape: the player
    exactly where they stood, the world and its unsaved changes as they were
"""
import sys, os, io, json, hashlib, threading, http.server, functools
from PIL import Image
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from serve_tile import start as serve_tile

TILE, HOSTHTML, EXPECTED, OUTP = sys.argv[1:5]
results = []
def ok(label, cond, extra=''):
    results.append((bool(cond), label, extra))
    print(('PASS ' if cond else 'FAIL ') + label + (f'  [{extra}]' if extra else ''), flush=True)

START = {'generator': 'mandala', 'version': 1, 'seed': 4422, 'choices': {'family': 'rivers', 'points': 8, 'palette': 'desert'}}

# ---------- the tile's files ----------
man = json.load(open(os.path.join(TILE, 'manifest.json')))
files = ['index.html' if k == '/' else k.lstrip('/') for k in man['resources']]
sizes = [os.path.getsize(os.path.join(TILE, f)) for f in files]
ok('the tile ships the Mandala, Storybook and Winter packs, each labelled TBLOCKS1',
   all(open(os.path.join(TILE, 'static/packs', n), 'rb').read(8) == b'TBLOCKS1' for n in ('mandala.zip.bin', 'storybook.zip.bin', 'winter.zip.bin')))
ok('the generator ships as mandala-gen.js; no Soria Moria', os.path.exists(os.path.join(TILE, 'mandala-gen.js'))
   and not os.path.exists(os.path.join(TILE, 'static/soria-moria.cw.bin')))
ok('within Robin\'s limits (10 MiB a file, 25 MiB in all, 256 files)', max(sizes) <= 10 * 2**20 and sum(sizes) <= 25 * 2**20 and len(files) <= 256,
   f'{len(files)} files, {sum(sizes):,} bytes')
ok('the manifest names Mandala Blocks', man['name'] == 'Mandala Blocks', man['name'])

base, srv, _ = serve_tile(TILE)
hostdir = os.path.join(os.path.dirname(OUTP) or '.', 'testhost-roll'); os.makedirs(hostdir, exist_ok=True)
open(os.path.join(hostdir, 'index.html'), 'w').write(open(HOSTHTML).read())
# a small plain world for the host to hand over (64 x 32 x 64, grass on dirt), as check_round8.py makes it
import gzip, struct
def nm(n): e = n.encode(); return struct.pack('>H', len(e)) + e
def flat_world():
    W, H, L = 64, 32, 64
    blocks = bytearray(W * H * L)
    for y in range(H):
        v = 7 if y == 0 else 3 if y < 12 else 2 if y == 12 else 0
        if v: blocks[y * W * L:(y + 1) * W * L] = bytes([v]) * (W * L)
    nbt = (b'\x0a' + nm('ClassicWorld') + b'\x01' + nm('FormatVersion') + b'\x01'
           + b'\x07' + nm('UUID') + struct.pack('>i', 16) + bytes(16)
           + b'\x02' + nm('X') + struct.pack('>h', W) + b'\x02' + nm('Y') + struct.pack('>h', H) + b'\x02' + nm('Z') + struct.pack('>h', L)
           + b'\x0a' + nm('Spawn') + b'\x02' + nm('X') + struct.pack('>h', 32) + b'\x02' + nm('Y') + struct.pack('>h', 14)
           + b'\x02' + nm('Z') + struct.pack('>h', 32) + b'\x00'
           + b'\x07' + nm('BlockArray') + struct.pack('>i', len(blocks)) + bytes(blocks) + b'\x00')
    return gzip.compress(nbt)
open(os.path.join(hostdir, 'gift.cw'), 'wb').write(flat_world())
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
hs = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=hostdir))
threading.Thread(target=hs.serve_forever, daemon=True).start()
HBASE = f'http://localhost:{hs.server_address[1]}/index.html'

expected = json.load(open(EXPECTED))
# where the buttons are in a 960 x 540 box (the game's layout units are CSS pixels here)
START_WALK, START_NEW = (378, 490), (582, 490)
NW = {'family': (480, 145), 'points': (480, 195), 'palette': (480, 245), 'seed': (480, 295),
      'roll': (378, 355), 'walk': (582, 355), 'back': (480, 495)}
PAUSE_NEW, PAUSE_ABOVE = (320, 345), (640, 345)

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader'])
    def hostpage(mode, query='', wait=14000):
        ctx = b.new_context(viewport={'width': 960, 'height': 540})
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(f'{HBASE}?{query}tile={base}/#{mode}'); pg.wait_for_timeout(wait)
        fr = pg.frames[1]
        return ctx, pg, fr, errs
    def R(fr, i): return fr.evaluate(f'Module._Tile_TestRoll({i})')     # 0 view from above, 1 screen, 2 clouds, 3 kept
    def state(fr): return fr.evaluate('Module.tileRoll.state()')
    def player(fr): return fr.evaluate('[0,1,2,3,4].map(i => Math.round(Module._Tile_TestPlayer(i) * 100) / 100)')
    def click(pg, xy, wait=1500, button='left'):
        pg.mouse.move(*xy); pg.wait_for_timeout(150); pg.mouse.click(*xy, button=button); pg.wait_for_timeout(wait)
    def settle(fr, ms=30000):   # a roll finished
        fr.wait_for_function('!Module.tileRoll.state().busy', timeout=ms); fr.page.wait_for_timeout(400)
    def shot(pg, name): pg.screenshot(path=f'{OUTP}-{name}.png', timeout=90000)

    # 1. the generator in this browser, from the tile's own file
    ctx, pg, fr, errs = hostpage('worlds')
    got = fr.evaluate("""async (keys) => {
      const out = {};
      for (const k of keys) {
        const [f, n, p, s] = k.split('-');
        const r = MandalaGen.roll({ seed: +s, choices: { family: f, points: +n, palette: p } });
        const h = await crypto.subtle.digest('SHA-256', r.cw);
        out[k] = Array.from(new Uint8Array(h)).map(x => x.toString(16).padStart(2, '0')).join('');
      }
      return out; }""", list(expected))
    same = sum(1 for k in expected if got.get(k) == expected[k])
    ok('the tile\'s generator gives every recorded version 1 world byte for byte in Chromium', same == len(expected), f'{same} of {len(expected)}')

    # 2. the start
    ok('the start: the view from above and the start screen', R(fr, 0) == 1 and R(fr, 1) == 1, f'{R(fr, 0)} {R(fr, 1)}')
    ok('the clouds lifted out of the view (4096)', R(fr, 2) == 4096, str(R(fr, 2)))
    st = state(fr)
    ok('the starting world is Rivers, 8 points, Desert stone, seed 4422', st['recipe'] == START and st['shown'] == START, json.dumps(st['recipe']))
    name = 'Rivers - 8 points - Desert stone - seed 4422.cw'
    data = fr.evaluate(f"Array.from(CCFS.readFile('maps/{name}'))")
    mine = fr.evaluate(f"MandalaGen.roll({json.dumps(START)}).cw.length")
    ok('the world file the game opened is the rolled 4422, as named', len(data) == mine and fr.evaluate(
        f"(() => {{ const a = CCFS.readFile('maps/{name}'), b = MandalaGen.roll({json.dumps(START)}).cw; return a.length === b.length && a.every((v, i) => v === b[i]); }})()"),
        f'{len(data):,} bytes')
    ok('the start\'s line reads the recipe', fr.evaluate('Module.tileRoll.text(11)') == 'Rivers · 8 points · Desert stone · seed 4422', fr.evaluate('Module.tileRoll.text(11)'))
    packs = sorted(os.path.basename(x) for x in fr.evaluate("CCFS.readdir('texpacks')"))
    ok('texpacks/ holds Mandala.zip, Storybook.zip, Winter.zip (and default.zip, the base)', packs == ['Mandala.zip', 'Storybook.zip', 'Winter.zip', 'default.zip'], str(packs))
    ok('the Mandala pack is in use (and is the base)', fr.evaluate("(() => { const a = CCFS.readFile('texpacks/default.zip'), b = CCFS.readFile('texpacks/Mandala.zip'); return a.length === b.length; })()"))
    shot(pg, '1-start')
    pg.frame_locator('#t').locator('canvas').focus()
    ok('Escape on the start does nothing (no pause menu)', (pg.keyboard.press('Escape'), pg.wait_for_timeout(800), R(fr, 1))[2] == 1)

    # 3. Walk in (by the keys: down to Walk in, Enter; a click would let the test's own mouse turn the view where the
    # host allows pointer lock)
    pg.frame_locator('#t').locator('canvas').focus()
    pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(200); pg.keyboard.press('Enter'); pg.wait_for_timeout(2500)
    pl = player(fr)
    ok('Walk in: the view from above and the screen gone', R(fr, 0) == 0 and R(fr, 1) == 0, f'{R(fr, 0)} {R(fr, 1)}')
    ok('Walk in: the player at spot B (127.5, 33, 225.5), facing the centre (yaw 0), looking a little up',
       abs(pl[0] - 127.5) < 0.6 and abs(pl[2] - 225.5) < 0.6 and pl[1] >= 32.9 and abs(((pl[3] + 180) % 360) - 180) < 30, str(pl))
    ok('Walk in: the world\'s own clouds back (96, as the generator writes them)', R(fr, 2) == 96, str(R(fr, 2)))
    shot(pg, '2-walked-in')

    # 4. a block placed, then "New world..." from the pause menu
    fr.evaluate('Module._Tile_TestMove(127.5, 33, 225.5, 0, 70)'); pg.wait_for_timeout(300)
    fr.evaluate('Module._Tile_TestHold(45)')   # brick
    below = fr.evaluate('Module._Tile_TestGetBlock(127, 34, 225)')
    click(pg, (480, 270), 900, 'right')
    placed = [fr.evaluate(f'Module._Tile_TestGetBlock(127, {y}, {z})') for y in (33, 34) for z in (224, 225, 226)]
    changed0 = fr.evaluate('Module._Tile_Changed()')
    at0 = player(fr)
    ok('a block placed before "New world" (the world has unsaved changes)', 45 in placed and changed0 == 1, f'{placed} changed={changed0}')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
    shot(pg, '3-pause')
    click(pg, PAUSE_NEW, 300)
    settle(fr)
    ok('"New world..." in the pause menu opens the screen over the view from above, the world kept',
       R(fr, 1) == 2 and R(fr, 0) == 1 and R(fr, 3) == 1, f'{R(fr, 1)} {R(fr, 0)} {R(fr, 3)}')
    ok('the screen starts from the world\'s recipe', state(fr)['choices'] == START['choices'] and state(fr)['seed'] == 4422)
    pg.wait_for_timeout(6000); shot(pg, '4-newworld')

    # 5. the choices
    click(pg, NW['family'], 200); settle(fr)
    s1 = state(fr)
    ok('a click on Family: the next family (Terraces), the seed kept, the world behind remade',
       s1['choices']['family'] == 'terraces' and s1['seed'] == 4422 and s1['shown']['choices']['family'] == 'terraces', json.dumps(s1['shown']))
    click(pg, NW['family'], 200, 'right'); settle(fr)
    ok('a right click on Family: back to Rivers', state(fr)['choices']['family'] == 'rivers', state(fr)['choices']['family'])
    for _ in range(3): click(pg, NW['family'], 200); settle(fr)       # rivers -> terraces -> garden -> amphitheatre
    pts = []
    for _ in range(4): click(pg, NW['points'], 200); settle(fr); pts.append(state(fr)['choices']['points'])
    ok('Points offers only the family\'s counts (Amphitheatre: 6, 8, 12)', set(pts) <= {6, 8, 12} and len(set(pts)) == 3, str(pts))
    pg.mouse.move(900, 60); pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(200); pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(200)
    pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(200)
    pal0 = state(fr)['choices']['palette']; pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(300); settle(fr)
    pal1 = state(fr)['choices']['palette']; pg.keyboard.press('ArrowLeft'); pg.wait_for_timeout(300); settle(fr)
    ok('the arrow keys: down to Palette, right and left through its options', pal1 != pal0 and state(fr)['choices']['palette'] == pal0, f'{pal0} -> {pal1} -> {state(fr)["choices"]["palette"]}')
    before = state(fr)
    fr.evaluate("window.__sawBusy = false; window.__busyWatch = setInterval(() => { if (Module.tileRoll.busy() && Module._Tile_TestRoll(1) === 2) window.__sawBusy = true; }, 2)")
    click(pg, NW['roll'], 100); settle(fr)
    busy = fr.evaluate('clearInterval(window.__busyWatch), window.__sawBusy')
    after = state(fr)
    ok('Roll: only the seed changes (and "Rolling..." while it rolls)', after['seed'] != before['seed'] and after['choices'] == before['choices'] and busy,
       f'{before["seed"]} -> {after["seed"]}, busy={busy}')
    click(pg, NW['seed'], 600)
    ok('the Seed line becomes a typed box', R(fr, 1) == 3, str(R(fr, 1)))
    shot(pg, '5-typing')
    pg.keyboard.type('31337'); pg.keyboard.press('Enter'); pg.wait_for_timeout(300); settle(fr)
    ok('a typed seed and Enter: that seed rolled, the box a button again', state(fr)['seed'] == 31337 and state(fr)['shown']['seed'] == 31337 and R(fr, 1) == 2,
       f'{state(fr)["seed"]} screen {R(fr, 1)}')
    click(pg, NW['seed'], 600); pg.keyboard.type('999'); pg.keyboard.press('Escape'); pg.wait_for_timeout(600)
    ok('Esc in the typed box: the seed left as it was, the screen still open', state(fr)['seed'] == 31337 and R(fr, 1) == 2, f'{state(fr)["seed"]} screen {R(fr, 1)}')
    times = state(fr)['times']

    # 6. Back
    click(pg, NW['back'], 2500)
    at1 = player(fr)
    placed1 = [fr.evaluate(f'Module._Tile_TestGetBlock(127, {y}, {z})') for y in (33, 34) for z in (224, 225, 226)]
    ok('Back: the screen and the view from above gone', R(fr, 1) == 0 and R(fr, 0) == 0)
    ok('Back: the world the player was in, with the block placed before', placed1 == placed, f'{placed1}')
    ok('Back: the player where they stood', all(abs(a - c) < 0.2 for a, c in zip(at0[:3], at1[:3])), f'{at0} -> {at1}')
    ok('Back: unsaved changes kept, the recipe still 4422', fr.evaluate('Module._Tile_Changed()') == 1 and state(fr)['recipe'] == START, json.dumps(state(fr)['recipe']))
    ok('Back: the world\'s name kept', fr.evaluate("(() => { try { return CCFS.readdir('maps').length } catch (e) { return -1 } })()") >= 1)

    # 6b. "View from above..." (round 2): the world as it is, then back exactly where the player stood
    at2 = player(fr); ch2 = fr.evaluate('Module._Tile_Changed()')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
    shot(pg, '6-pause-two-buttons')
    click(pg, PAUSE_ABOVE, 2500)
    ok('"View from above..." in the pause menu: its screen over the view from above', R(fr, 1) == 4 and R(fr, 0) == 1, f'{R(fr, 1)} {R(fr, 0)}')
    blocks_above = [fr.evaluate(f'Module._Tile_TestGetBlock(127, {y}, {z})') for y in (33, 34) for z in (224, 225, 226)]
    ok('View from above: the world as it is (the block placed is there), nothing kept or rolled', blocks_above == placed and R(fr, 3) == 0
       and state(fr)['recipe'] == START, f'{blocks_above}')
    pg.wait_for_timeout(4000); shot(pg, '6b-above')
    pg.frame_locator('#t').locator('canvas').focus(); pg.keyboard.press('Escape'); pg.wait_for_timeout(1500)
    at3 = player(fr)
    ok('View from above, Escape: back in the game, the player exactly where they stood and facing the same way',
       R(fr, 0) == 0 and R(fr, 1) == 0 and all(abs(a - c) < 0.05 for a, c in zip(at2, at3)), f'{at2} -> {at3}')
    ok('View from above: unsaved changes as they were, the clouds back', fr.evaluate('Module._Tile_Changed()') == ch2 and R(fr, 2) == 96)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900); click(pg, PAUSE_ABOVE, 2000)
    pg.frame_locator('#t').locator('canvas').focus(); pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(200); pg.keyboard.press('Enter'); pg.wait_for_timeout(1500)
    ok('View from above, Walk in: back in the game, where they stood', R(fr, 0) == 0 and all(abs(a - c) < 0.05 for a, c in zip(at2, player(fr))), str(player(fr)))

    # 7. a rolled world walked into, built on and saved: world-saved carries its recipe
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900); click(pg, PAUSE_NEW, 300); settle(fr)
    click(pg, NW['family'], 200); settle(fr)           # Terraces, seed 4422
    want = state(fr)['shown']
    click(pg, NW['walk'], 2500)
    ok('Walk in from "New world": the rolled world, its recipe', state(fr)['recipe'] == want and R(fr, 0) == 0, json.dumps(state(fr)['recipe']))
    pl = player(fr)
    ok('Walk in (Terraces): the world\'s own spawn on the ring path', abs(pl[0] - 128.5) < 0.6 and abs(pl[2] - 245.5) < 0.6, str(pl))
    ok('Walk in: no world kept any more', R(fr, 3) == 0)
    def save():
        n0 = pg.evaluate('hostLog.filter(e => e.kind === "world-saved").length')
        fr.evaluate('Module._Tile_SaveWorld()')
        try: pg.wait_for_function(f'hostLog.filter(e => e.kind === "world-saved").length > {n0}', timeout=20000)
        except Exception: pass
        pg.wait_for_timeout(300)
        names = pg.evaluate('Object.keys(savedWorlds)')
        return pg.evaluate(f'savedMeta[{json.dumps(names[-1])}]') if len(names) > n0 or names else None, names
    meta, names = save()
    ok('world-saved carries the recipe (MB5\'s shape)', meta and meta.get('recipe') == want, json.dumps(meta and meta.get('recipe')))
    ok('the saved world\'s name is the recipe in words', any(n.startswith('Terraces - 8 points - Desert stone - seed 4422') for n in names), str(names))
    fr.evaluate('Module._Tile_TestMove(128.5, 30, 240.5, 0, 70)'); pg.wait_for_timeout(300)
    click(pg, (480, 270), 900, 'right')
    meta2, _ = save()
    ok('built on and saved again: still its recipe (S3-6)', meta2 and meta2.get('recipe') == want, json.dumps(meta2 and meta2.get('recipe')))

    # 8. a host's world closes the screens and has no recipe
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900); click(pg, PAUSE_NEW, 300); settle(fr)
    pg.evaluate('fetch("gift.cw").then(r => r.arrayBuffer()).then(b => sendWorld("gift.cw", b))'); pg.wait_for_timeout(3000)
    ok('a host\'s world (world-load) closes "New world" and the view from above', R(fr, 1) == 0 and R(fr, 0) == 0, f'{R(fr, 1)} {R(fr, 0)}')
    ok('a host\'s world has no recipe from the tile', state(fr)['recipe'] is None)
    meta3, names3 = save()
    ok('saving the host\'s world: no recipe in world-saved', meta3 is not None and 'recipe' not in {k: v for k, v in meta3.items() if v is not None}, json.dumps(meta3 and {k: meta3[k] for k in ('pack', 'recipe') if k in meta3}))
    ok('no errors on the page', not errs, '; '.join(errs)[:300])
    ctx.close()

    # 9. Back from "New world" opened at the start: the start again
    ctx, pg, fr, errs = hostpage('offline')
    click(pg, START_NEW, 300); settle(fr)
    click(pg, NW['palette'], 200); settle(fr)
    click(pg, NW['back'], 300); settle(fr)
    ok('from the start, Back: the start again, over the view from above', R(fr, 1) == 1 and R(fr, 0) == 1, f'{R(fr, 1)} {R(fr, 0)}')
    ok('from the start, Back: the starting world shown again', state(fr)['shown'] == START and state(fr)['recipe'] == START, json.dumps(state(fr)['shown']))
    ctx.close()

    # 11. grabbing the view by mouse (round 2)
    ctx, pg, fr, errs = hostpage('offline')
    V = lambda: fr.evaluate('[7,8,9,10,11].map(i => Module._Tile_TestRoll(i))')   # yaw, pitch (x100), zoom (x1000), held, spin (x1000)
    v0 = V(); pg.wait_for_timeout(1500); v1 = V()
    ok('the view from above turns by itself at first', v1[0] != v0[0] and v0[4] == 1000, f'{v0} -> {v1}')
    pg.mouse.move(150, 200); pg.mouse.down(); pg.wait_for_timeout(200)
    held = V()
    for i in range(10): pg.mouse.move(150 + 20 * (i + 1), 200); pg.wait_for_timeout(40)
    v2 = V()
    turned = ((v2[0] - held[0]) / 100.0) % 360
    ok('a mouse drag on empty space: held, the turn stopped, and the world turned the way the mouse went (200 units: about 60 degrees)',
       held[3] == 1 and v2[4] == 0 and 50 <= turned <= 70, f'{held} -> {v2}, {turned:.1f} degrees')
    for i in range(10): pg.mouse.move(350, 200 + 30 * (i + 1)); pg.wait_for_timeout(40)
    vt = V()
    for i in range(23): pg.mouse.move(350, 500 - 20 * (i + 1)); pg.wait_for_timeout(40)   # (staying inside the box)
    vb = V()
    pg.mouse.up(); pg.wait_for_timeout(300)
    ok('dragging down and up tilts the view, held between 25 and 90 degrees (straight down)', vt[1] == 9000 and vb[1] == 2500, f'{vt[1] / 100} then {vb[1] / 100}')
    D = lambda: fr.evaluate('Module._Tile_TestRoll(12)')
    d_flat = D(); pg.mouse.down(); pg.mouse.move(350, 380, steps=6); d_steep = D(); pg.mouse.up()
    ok('tilting doesn\'t zoom: the view\'s distance stays the same from flat to steep (round 2\'s fix)', d_flat == d_steep and V()[1] != 2500, f'{d_flat} {d_steep}')
    let_go = V(); pg.wait_for_timeout(2000); mid = V(); pg.wait_for_timeout(4500); later = V()
    ok('let go: the turn waits (still after 2 s), then comes back (turning again after 6.5 s)',
       let_go[3] == 0 and mid[4] == 0 and mid[0] == let_go[0] and later[4] > 0 and later[0] != mid[0], f'{let_go} {mid} {later}')
    for _ in range(3): pg.mouse.move(150, 200); pg.mouse.wheel(0, -100); pg.wait_for_timeout(150)
    z1 = V()[2]
    for _ in range(20): pg.mouse.wheel(0, -100); pg.wait_for_timeout(60)
    z2 = V()[2]
    for _ in range(30): pg.mouse.wheel(0, 100); pg.wait_for_timeout(60)
    z3 = V()[2]
    far_mid = D()
    pg.mouse.move(150, 200); pg.mouse.down(); pg.mouse.move(150, 30, steps=6); pg.mouse.up(); far_flat = D()
    pg.mouse.down(); pg.mouse.move(150, 500, steps=6); pg.mouse.up(); far_steep = D()
    ok('the wheel zooms in (no nearer than a quarter of the whole-world distance) and out (to half again beyond it)', z1 < 780 and z2 == 250 and z3 == 1500, f'{z1} {z2} {z3}')
    ok('zoomed right out, the same distance at every tilt (flat, middle, steep)', far_flat == far_mid == far_steep, f'{far_flat} {far_mid} {far_steep}')
    for _ in range(4): pg.mouse.wheel(0, -100); pg.wait_for_timeout(60)
    pg.mouse.move(150, 200); pg.mouse.down(); pg.mouse.move(250, 260, steps=5); pg.mouse.up(); pg.wait_for_timeout(200)
    keep = V()
    click(pg, START_NEW, 300); settle(fr); click(pg, NW['palette'], 200); settle(fr)
    after = V()
    ok('a new roll keeps the angle, tilt and zoom', abs(after[1] - keep[1]) < 2 and after[2] == keep[2] and abs(((after[0] - keep[0]) / 100 + 180) % 360 - 180) < 25,
       f'{keep} -> {after}')
    ok('a click on a button is still the button\'s (Palette cycled)', state(fr)['choices']['palette'] == 'jade', state(fr)['choices']['palette'])
    ctx.close()

    # 12. by touch: one finger turns, two pinch, lifting one of two never makes the view jump
    # (touches made in the page itself, so which finger lifts is exact; the game reads them as a phone's)
    tctx = b.new_context(viewport={'width': 960, 'height': 540}, has_touch=True)
    pg = tctx.new_page(); pg.goto(f'{HBASE}?tile={base}/#offline'); pg.wait_for_timeout(14000)
    fr = pg.frames[1]
    fr.evaluate("""0, window.__touch = function (kind, changed, down) {
      var c = document.getElementById('canvas');
      var T = function (p) { return new Touch({ identifier: p[0], target: c, clientX: p[1], clientY: p[2], pageX: p[1], pageY: p[2], screenX: p[1], screenY: p[2] }); };
      c.dispatchEvent(new TouchEvent(kind, { bubbles: true, cancelable: true, changedTouches: changed.map(T), touches: down.map(T), targetTouches: down.map(T) }));
    }, 0""")
    def touch(kind, changed, down):
        fr.evaluate('([k, c, d]) => __touch(k, c, d)', [kind, changed, down]); pg.wait_for_timeout(60)
    touch('touchstart', [[0, 150, 250]], [[0, 150, 250]]); touch('touchend', [[0, 150, 250]], []); pg.wait_for_timeout(500)
    a0 = V()
    touch('touchstart', [[0, 150, 250]], [[0, 150, 250]])
    for i in range(10): touch('touchmove', [[0, 150 + 20 * (i + 1), 250]], [[0, 150 + 20 * (i + 1), 250]])
    a1 = V()
    turned = ((a1[0] - a0[0]) / 100.0) % 360
    ok('touch: one finger turns the view the way it goes (200 units: about 60 degrees)', 45 <= turned <= 75 and a1[3] == 1, f'{a0} -> {a1}, {turned:.1f}')
    touch('touchend', [[0, 350, 250]], [])
    touch('touchstart', [[0, 350, 250]], [[0, 350, 250]])
    touch('touchstart', [[1, 450, 250]], [[0, 350, 250], [1, 450, 250]])
    for i in range(8):
        f0, f1 = [0, 350 - 15 * (i + 1), 250], [1, 450 + 15 * (i + 1), 250]
        touch('touchmove', [f0, f1], [f0, f1])
    a2 = V()
    ok('touch: two fingers pinch apart to zoom in, without turning', a2[2] < a1[2] and a2[0] == a1[0], f'{a1} -> {a2}')
    touch('touchend', [[0, 230, 250]], [[1, 570, 250]])      # the first finger lifts; the second carries on from where it is
    a3 = V()
    touch('touchmove', [[1, 580, 250]], [[1, 580, 250]])     # 10 units on
    a4 = V()
    jump = ((a4[0] - a3[0]) / 100.0 + 180) % 360 - 180
    ok('touch: when one of two fingers lifts, the other turns on smoothly from where it is (no jump)', abs(jump - 3.0) < 1.0 and a4[2] == a3[2], f'{a3} -> {a4}: {jump:.2f} degrees')
    touch('touchend', [[1, 580, 250]], [])
    pg.wait_for_timeout(300)
    ok('touch: all fingers up, the view let go', V()[3] == 0)
    touch('touchstart', [[0, 582, 490]], [[0, 582, 490]]); touch('touchend', [[0, 582, 490]], []); pg.wait_for_timeout(1500)
    ok('touch: a tap on a button is still the button\'s ("New world...")', R(fr, 1) == 2, str(R(fr, 1)))
    tctx.close()

    # 13. a controller: the right stick turns and tilts, the triggers zoom
    PAD = """(() => {
      const pad = { id: 'Test pad (STANDARD GAMEPAD)', index: 0, connected: true, mapping: 'standard', timestamp: 1,
        buttons: Array.from({ length: 17 }, () => ({ pressed: false, touched: false, value: 0 })), axes: [0, 0, 0, 0] };
      navigator.getGamepads = () => [pad, null, null, null];
      window.__padButton = (i, on) => { pad.buttons[i] = { pressed: on, touched: on, value: on ? 1 : 0 }; pad.timestamp++; };
      window.__padAxis = (i, v) => { pad.axes[i] = v; pad.timestamp++; };
    })();"""
    pctx = b.new_context(viewport={'width': 960, 'height': 540}); pctx.add_init_script(PAD)
    pg = pctx.new_page(); pg.goto(f'{HBASE}?tile={base}/#offline'); pg.wait_for_timeout(14000)
    fr = pg.frames[1]
    fr.evaluate('__padButton(12, true)'); pg.wait_for_timeout(150); fr.evaluate('__padButton(12, false)'); pg.wait_for_timeout(600)   # wakes the pad
    # (a gentle push: the web build scales the stick by 8, so a full push turns several hundred degrees a second and a
    # reading across 180 degrees would wrap)
    c0 = V(); fr.evaluate('__padAxis(2, 0.15)'); pg.wait_for_timeout(700); fr.evaluate('__padAxis(2, 0)'); c1 = V()
    turned = abs(((c1[0] - c0[0]) / 100.0 + 180) % 360 - 180)
    ok('controller: the right stick turns the view (and stops the slow turn)', 10 <= turned <= 120 and c1[4] == 0, f'{c0} -> {c1}, {turned:.1f}')
    # building together's round (MT7, owner): the stick slowed from 1.20 to 0.77 degrees a unit: a gentle push turns about
    # 45 degrees a second (version 2's about 72); timed in the page around a hold of 400 ms, three times
    rates = []
    for _ in range(3):
        y0 = fr.evaluate('Module._Tile_TestRoll(7)'); t0 = fr.evaluate('performance.now()')
        fr.evaluate('__padAxis(2, 0.15)'); pg.wait_for_timeout(400); fr.evaluate('__padAxis(2, 0)')
        t1 = fr.evaluate('performance.now()'); pg.wait_for_timeout(300); y1 = fr.evaluate('Module._Tile_TestRoll(7)')
        rates.append(abs(((y1 - y0) / 100.0 + 180) % 360 - 180) / ((t1 - t0) / 1000.0))
    rate = sorted(rates)[1]
    ok('controller: a gentle push on the right stick turns about 45 degrees a second (MT7; version 2 about 72)', 38 <= rate <= 54, [round(r, 1) for r in rates])
    fr.evaluate('__padAxis(3, 0.8)'); pg.wait_for_timeout(500); fr.evaluate('__padAxis(3, 0)'); c2 = V()
    ok('controller: the right stick up and down tilts it', c2[1] != c1[1], f'{c1[1]} -> {c2[1]}')
    fr.evaluate('__padButton(7, true)'); pg.wait_for_timeout(900); fr.evaluate('__padButton(7, false)'); c3 = V()
    fr.evaluate('__padButton(6, true)'); pg.wait_for_timeout(600); fr.evaluate('__padButton(6, false)'); c4 = V()
    ok('controller: RT zooms in, LT zooms out', c3[2] < c2[2] and c4[2] > c3[2], f'{c2[2]} -> {c3[2]} -> {c4[2]}')
    ok('controller: the left stick still moves between buttons (the screen stays open)', R(fr, 1) == 1)
    pctx.close()

    # 14. straight down, centred (round 2's fix): the ring a true circle, its middle 3% above the box's middle
    import numpy as np
    def ring_box(im, top=40, bottom=458):
        a = np.asarray(im.convert('RGB')).astype(int); r, g, b_ = a[..., 0], a[..., 1], a[..., 2]
        m = (r > 120) & (r < 205) & (r - b_ < 42) & (r - b_ > 10) & (g * 100 >= r * 90) & (g <= r)   # the ring path's warm grey
        m[:top] = False; m[bottom:] = False
        cols = np.nonzero(m.sum(axis=0) >= 4)[0]; rows = np.nonzero(m.sum(axis=1) >= 4)[0]
        return cols.min(), cols.max(), rows.min(), rows.max()
    ctx, pg, fr, errs = hostpage('offline')
    pg.mouse.move(150, 120); pg.mouse.down(); pg.mouse.move(150, 520, steps=10); pg.mouse.up()
    for _ in range(6): pg.mouse.wheel(0, 100); pg.wait_for_timeout(80)   # right out: the whole ring clear of the buttons
    pg.wait_for_timeout(8000)
    tilt = V()[1]
    im = Image.open(io.BytesIO(pg.screenshot(timeout=90000))); im.save(f'{OUTP}-14-straight-down.png')
    x0, x1, y0, y1 = ring_box(im)
    cx, cy, w, h = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    ok('straight down: the tilt reaches 90 degrees', tilt == 9000, str(tilt / 100))
    ok('straight down: the ring is a true circle (as wide as it is tall)', abs(w - h) <= max(4, 0.02 * w), f'{w} x {h}')
    ok('straight down: the ring\'s middle 3% above the box\'s middle (480, 254), within 5 px', abs(cx - 480) <= 5 and abs(cy - 253.8) <= 5, f'({cx}, {cy})')
    ctx.close()

    # 15. left and right between buttons side by side; the pause menu's stepping order (round 2's fixes)
    ctx, pg, fr, errs = hostpage('offline')
    pg.frame_locator('#t').locator('canvas').focus()
    pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(200); pg.keyboard.press('Enter'); pg.wait_for_timeout(300); settle(fr)
    ok('the start: right highlights "New world..." (Enter opens it)', R(fr, 1) == 2, str(R(fr, 1)))
    for _ in range(4): pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(120)       # Family, Points, Palette, Seed
    pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(120)                              # Roll
    pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(150); pg.keyboard.press('ArrowLeft'); pg.wait_for_timeout(150)
    pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(150); pg.keyboard.press('Enter'); pg.wait_for_timeout(2000)
    ok('New world: right and left between Roll and Walk in (Enter on Walk in walks in)', R(fr, 0) == 0 and R(fr, 1) == 0, f'{R(fr, 0)} {R(fr, 1)}')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
    for _ in range(7): pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(120)        # the six, then the new row
    pg.keyboard.press('Enter'); pg.wait_for_timeout(300); settle(fr)
    ok('the pause menu: down from the six reaches "New world..." next', R(fr, 1) == 2, str(R(fr, 1)))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(2000)                                # Back
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
    for _ in range(7): pg.keyboard.press('ArrowDown'); pg.wait_for_timeout(120)
    pg.keyboard.press('ArrowRight'); pg.wait_for_timeout(150); pg.keyboard.press('Enter'); pg.wait_for_timeout(1500)
    ok('the pause menu: right from "New world..." to "View from above..."', R(fr, 1) == 4, str(R(fr, 1)))
    ctx.close()
    pctx = b.new_context(viewport={'width': 960, 'height': 540}); pctx.add_init_script(PAD)
    pg = pctx.new_page(); pg.goto(f'{HBASE}?tile={base}/#offline'); pg.wait_for_timeout(14000); fr = pg.frames[1]
    def pad(i): fr.evaluate(f'__padButton({i}, true)'); pg.wait_for_timeout(150); fr.evaluate(f'__padButton({i}, false)'); pg.wait_for_timeout(250)
    pad(10)                                    # wakes the pad (a press of the left stick: nothing in menus)
    pad(15); pad(0); pg.wait_for_timeout(800); settle(fr)                               # D-pad right, A
    ok('controller: the D-pad\'s right on the start highlights "New world..." (A opens it)', R(fr, 1) == 2, str(R(fr, 1)))
    pctx.close()

    # 10. a host's world in the welcome wins: no start
    ctx, pg, fr, errs = hostpage('gift')
    ok('a host\'s world in the welcome: no start, no view from above, no recipe', R(fr, 1) == 0 and R(fr, 0) == 0 and state(fr)['recipe'] is None,
       f'{R(fr, 1)} {R(fr, 0)} {state(fr)["recipe"]}')
    ctx.close()
    b.close()

print('roll times in this browser (ms):', times)
n = sum(1 for r in results if r[0])
print(f'\n{n} of {len(results)} checks pass')
sys.exit(0 if n == len(results) else 1)
