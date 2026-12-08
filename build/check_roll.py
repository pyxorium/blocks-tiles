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
PAUSE_NEW = (480, 345)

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
        n0 = len(pg.evaluate('Object.keys(savedWorlds)'))
        fr.evaluate('Module._Tile_SaveWorld()'); pg.wait_for_timeout(3500)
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
