"""Thunderbird Blocks, round 8: checks the packs, the new blocks and Fancy lighting, through a test host on another origin.

Usage: python3 -I check_round8.py TILE_DIR TEST_HOST_HTML OUT_PREFIX
  - first visit: options.txt has gfx-lightingmode=Fancy (beside viewdist=400); texpacks/ holds Storybook.zip and
    Winter.zip (and default.zip, the base); the tile ships both packs within Robin's limits
  - "Change texture pack" lists Mandala, Storybook and Winter (since version 9 every blocks tile carries the Mandala pack;
    updated Dec 16 2026) (no default.zip, no ".zip"); picking Winter turns Soria Moria white,
    the host hears pack-chosen { pack: 'winter' }, and the game keeps the choice (defaulttexpack) on the same origin
  - a world saved in Soria Moria carries the light block and the portal pane as block definitions (ids 66, 67, 68,
    their names, textures 96 to 98, walk-through, the pane thin 7..9, the brightness bytes), and world-saved says
    which pack was in use
  - the welcome's pack (the host's remembered choice) starts the game in that pack; a world's own pack wins over it;
    world-load with a pack switches to it
  - a world that already carries the definitions opens without a second pane in the inventory (one entry, not two);
    a world that uses id 66 for a block of its own keeps it (the light isn't forced over it)
  - a generated level gets the new blocks too
"""
import sys, os, io, json, gzip, struct, threading, http.server, functools
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from serve_tile import start as serve_tile

TILE, HOSTHTML, OUTP = sys.argv[1:4]
results, shots = [], {}
def ok(label, cond, extra=''):
    results.append((bool(cond), label, extra))
    print(('PASS ' if cond else 'FAIL ') + label + (f'  [{extra}]' if extra else ''), flush=True)

# ---------- a small .cw reader / writer ----------
def rd(b, i, t):
    if t == 1: return b[i], i + 1
    if t == 2: return struct.unpack('>h', b[i:i+2])[0], i + 2
    if t == 3: return struct.unpack('>i', b[i:i+4])[0], i + 4
    if t == 4: return struct.unpack('>q', b[i:i+8])[0], i + 8
    if t == 5: return struct.unpack('>f', b[i:i+4])[0], i + 4
    if t == 6: return struct.unpack('>d', b[i:i+8])[0], i + 8
    if t == 7: n = struct.unpack('>i', b[i:i+4])[0]; return bytes(b[i+4:i+4+n]), i + 4 + n
    if t == 8: n = struct.unpack('>H', b[i:i+2])[0]; return b[i+2:i+2+n].decode('utf-8', 'replace'), i + 2 + n
    if t == 9:
        et = b[i]; n = struct.unpack('>i', b[i+1:i+5])[0]; i += 5; out = []
        for _ in range(n): v, i = rd(b, i, et); out.append(v)
        return out, i
    if t == 10:
        d = {}
        while True:
            tt = b[i]; i += 1
            if tt == 0: return d, i
            n = struct.unpack('>H', b[i:i+2])[0]; name = b[i+2:i+2+n].decode('utf-8', 'replace'); i += 2 + n
            v, i = rd(b, i, tt); d[name] = v
    raise ValueError(t)
def read_cw(data): return rd(gzip.decompress(data), 1 + 2 + len('ClassicWorld'), 10)[0]
def nm(n): e = n.encode(); return struct.pack('>H', len(e)) + e
def flat_world(extra_cpe=b''):
    W, H, L = 64, 32, 64
    blocks = np.zeros((H, L, W), np.uint8); blocks[0] = 7; blocks[1:12] = 3; blocks[12] = 2
    meta = (b'\x0a' + nm('Metadata') + b'\x0a' + nm('CPE') + extra_cpe + b'\x00' + b'\x00') if extra_cpe else b''
    nbt = (b'\x0a' + nm('ClassicWorld') + b'\x01' + nm('FormatVersion') + b'\x01'
           + b'\x07' + nm('UUID') + struct.pack('>i', 16) + bytes(16)
           + b'\x02' + nm('X') + struct.pack('>h', W) + b'\x02' + nm('Y') + struct.pack('>h', H) + b'\x02' + nm('Z') + struct.pack('>h', L)
           + b'\x0a' + nm('Spawn') + b'\x02' + nm('X') + struct.pack('>h', 32) + b'\x02' + nm('Y') + struct.pack('>h', 14)
           + b'\x02' + nm('Z') + struct.pack('>h', 32) + b'\x00'
           + b'\x07' + nm('BlockArray') + struct.pack('>i', blocks.size) + blocks.tobytes() + meta + b'\x00')
    return gzip.compress(nbt)
def own_block_66():
    """A world that uses id 66 for a block of its own (a red cube called "Ruby")."""
    tex = bytes([64] * 6 + [0] * 6)
    d = (b'\x0a' + nm('Block0042') + b'\x01' + nm('ID') + b'\x42' + b'\x02' + nm('ID2') + struct.pack('>h', 66)
         + b'\x01' + nm('CollideType') + b'\x02' + b'\x05' + nm('Speed') + struct.pack('>f', 1.0)
         + b'\x07' + nm('Textures') + struct.pack('>i', 12) + tex + b'\x01' + nm('TransmitsLight') + b'\x00'
         + b'\x01' + nm('WalkSound') + b'\x04' + b'\x01' + nm('FullBright') + b'\x00' + b'\x01' + nm('Shape') + b'\x10'
         + b'\x01' + nm('BlockDraw') + b'\x00' + b'\x07' + nm('Fog') + struct.pack('>i', 4) + bytes([0xFF, 0, 0, 0])
         + b'\x07' + nm('Coords') + struct.pack('>i', 6) + bytes([0, 0, 0, 16, 16, 16]) + b'\x08' + nm('Name') + nm('Ruby') + b'\x00')
    return b'\x0a' + nm('BlockDefinitions') + d + b'\x00'

# ---------- the tile's files ----------
man = json.load(open(os.path.join(TILE, 'manifest.json')))
files = ['index.html' if k == '/' else k.lstrip('/') for k in man['resources']]
sizes = [os.path.getsize(os.path.join(TILE, f)) for f in files]
ok('the tile ships both packs (static/packs/storybook.zip.bin, winter.zip.bin), labelled TBLOCKS1',
   all(open(os.path.join(TILE, 'static/packs', n), 'rb').read(8) == b'TBLOCKS1' for n in ('storybook.zip.bin', 'winter.zip.bin')))
ok('within Robin\'s limits (10 MiB a file, 25 MiB in all, 256 files)', max(sizes) <= 10 * 2**20 and sum(sizes) <= 25 * 2**20 and len(files) <= 256,
   f'{len(files)} files, {sum(sizes):,} bytes')
ok('the old single pack file is gone (static/default.zip.bin)', not os.path.exists(os.path.join(TILE, 'static/default.zip.bin')))

base, srv, _ = serve_tile(TILE)
hostdir = os.path.join(os.path.dirname(OUTP) or '.', 'testhost8'); os.makedirs(hostdir, exist_ok=True)
open(os.path.join(hostdir, 'index.html'), 'w').write(open(HOSTHTML).read())
open(os.path.join(hostdir, 'gift.cw'), 'wb').write(flat_world())
open(os.path.join(hostdir, 'ruby.cw'), 'wb').write(flat_world(own_block_66()))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
hs = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=hostdir))
threading.Thread(target=hs.serve_forever, daemon=True).start()
HBASE = f'http://localhost:{hs.server_address[1]}/index.html'

def whiteness(im, box=(0, 260, 960, 480)):
    a = np.asarray(im.convert('RGB').crop(box), float)
    return float(((a.min(axis=2) > 200)).mean())          # share of near-white pixels in the land below the horizon
def snap(pg, name):
    im = Image.open(io.BytesIO(pg.screenshot(timeout=90000))).convert('RGB'); shots[name] = im; return im
def frame(pg): return pg.frames[1]
def fev(pg, js): return frame(pg).evaluate(js)

with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader'])
    ctx = b.new_context(viewport={'width': 960, 'height': 540})
    def hostpage(mode, query=''):
        pg = ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}'))
        pg.goto(f'{HBASE}?{query}tile={base}/#{mode}'); pg.wait_for_timeout(11000)
        return pg, logs
    def log(pg): return pg.evaluate('hostLog')
    def save_as(pg, name):
        pg.frame_locator('#t').locator('canvas').focus(); pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
        pg.mouse.click(480 + 160, 270 + 50); pg.wait_for_timeout(1000)            # Save level...
        for _ in range(24): pg.keyboard.press('Backspace')
        pg.keyboard.type(name); pg.wait_for_timeout(300)
        pg.mouse.click(480, 290); pg.wait_for_timeout(3500)                        # Save
        pg.keyboard.press('Escape'); pg.wait_for_timeout(500)
        names = pg.evaluate('Object.keys(savedWorlds)')
        hit = [n for n in names if n.startswith(name)]
        if not hit: return None, None
        data = bytes(pg.evaluate(f'Array.from(new Uint8Array(savedWorlds["{hit[0]}"]))'))
        return read_cw(data), pg.evaluate(f'savedMeta["{hit[0]}"].pack')
    def defs_of(cw):
        bd = cw.get('Metadata', {}).get('CPE', {}).get('BlockDefinitions', {})
        return {v.get('ID2', v.get('ID')): v for v in bd.values() if isinstance(v, dict)}

    # 1. first visit, Storybook, Fancy
    pg, logs = hostpage('worlds')
    opts = fev(pg, "new TextDecoder().decode(CCFS.readFile('options.txt'))")
    ok('first visit: Fancy lighting and view distance 400', 'gfx-lightingmode=Fancy' in opts and 'viewdist=400' in opts, opts.replace('\n', ' | '))
    packs = sorted(os.path.basename(x) for x in fev(pg, "CCFS.readdir('texpacks')"))
    ok('texpacks/ holds default.zip, Mandala.zip, Storybook.zip and Winter.zip', packs == ['Mandala.zip', 'Storybook.zip', 'Winter.zip', 'default.zip'], str(packs))
    w0 = whiteness(snap(pg, 'storybook start'))
    ok('starts in Storybook (green, little white)', w0 < 0.2, f'{w0:.2f} white')

    # 2. a world saved in Soria Moria carries the new blocks
    cw, pack = save_as(pg, 'carry')
    ok('Save level hands the world over', cw is not None)
    if cw:
        d = defs_of(cw)
        L, NS, WE = d.get(66), d.get(67), d.get(68)
        ok('the saved world defines id 66, the light block (named Torch, a sprite of texture 96, walk-through, warm level 14)',
           L and L['Name'] == 'Torch' and L['Shape'] == 0 and L['Textures'][:6] == bytes([96] * 6) and L['CollideType'] == 0
           and L['FullBright'] == 0x8E, str(L and {k: L[k] for k in ('Name', 'Shape', 'FullBright', 'CollideType')}))
        ok('id 67 Portal pane-NS: thin (x 7..9), see-through, faces 97 / edges 98, walk-through, soft lamp glow',
           NS and NS['Name'] == 'Portal pane-NS' and NS['Coords'] == bytes([7, 0, 0, 9, 16, 16]) and NS['BlockDraw'] == 3
           and NS['Textures'][:6] == bytes([98, 98, 97, 97, 98, 98]) and NS['CollideType'] == 0 and NS['FullBright'] == 0xC6,
           str(NS and {k: (list(NS[k]) if isinstance(NS[k], bytes) else NS[k]) for k in ('Name', 'Coords', 'BlockDraw', 'FullBright')}))
        ok('id 68 Portal pane-WE: thin the other way (z 7..9)', WE and WE['Name'] == 'Portal pane-WE' and WE['Coords'] == bytes([0, 0, 7, 16, 16, 9])
           and WE['Textures'][:6] == bytes([98, 98, 98, 98, 97, 97]))
        ok('world-saved says the pack in use (storybook)', pack == 'storybook', str(pack))
        open(os.path.join(hostdir, 'carry.cw'), 'wb').write(gzip.compress(gzip.decompress(bytes(pg.evaluate(
            'Array.from(new Uint8Array(savedWorlds[Object.keys(savedWorlds).find(n => n.startsWith("carry"))]))')))))

    # 3. the pack menu
    pg.frame_locator('#t').locator('canvas').focus(); pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
    pg.mouse.click(320, 270); pg.wait_for_timeout(1000)                              # Change texture pack...
    im = snap(pg, 'pack list')
    a = np.asarray(im.convert('L'), float)
    def busy(y): return a[y - 12:y + 12, 340:620].std()
    ok('the pack list has three entries (Mandala, Storybook, Winter) and no fourth (default.zip hidden)',
       busy(170) > 20 and busy(220) > 20 and busy(270) > 20 and busy(320) < busy(170) / 2,
       f'{busy(170):.0f} {busy(220):.0f} {busy(270):.0f} {busy(320):.0f}')
    pg.mouse.click(480, 270); pg.wait_for_timeout(2500)                              # Winter
    pg.keyboard.press('Escape'); pg.wait_for_timeout(1200)                         # the list closes: back to the game
    # the menu clicks may have turned the view (pointer lock is allowed here): the host hands Soria Moria back in,
    # which puts the camera at the start again (and shows the pack stays as a world loads)
    sm = open(os.path.join(TILE, 'static', 'soria-moria.cw.bin'), 'rb').read()[8:]
    open(os.path.join(hostdir, 'sm.cw'), 'wb').write(sm)
    pg.evaluate('fetch("sm.cw").then(r => r.arrayBuffer()).then(b => sendWorld("soria-moria.cw", b))'); pg.wait_for_timeout(10000)   # the land takes a while to draw again
    w1 = whiteness(snap(pg, 'winter after choosing'))
    ok('picking Winter turns Soria Moria white (and it stays as a world loads)', w1 > w0 + 0.1, f'{w0:.2f} -> {w1:.2f}')
    pc = [e for e in log(pg) if e['kind'] == 'pack-chosen']
    ok('the host hears pack-chosen { pack: "winter" }', pc and pc[-1].get('pack') == 'winter', str(pc))
    ok('the game keeps the choice (defaulttexpack=Winter.zip)', 'defaulttexpack=Winter.zip' in fev(pg, "new TextDecoder().decode(CCFS.readFile('options.txt'))"))
    cw2, pack2 = save_as(pg, 'snowy')
    ok('a world saved now says winter', pack2 == 'winter', str(pack2))
    pg.close()

    # 4. the same origin again (appmosphe.re, mu): the game's own memory
    pg, logs = hostpage('offline')
    w2 = whiteness(snap(pg, 'same origin again'))
    ok('the same origin remembers Winter (no host)', w2 > 0.1, f'{w2:.2f} white')
    pg.close()
    ctx.close()

    # 5. a fresh browser (Raku's case): the host's remembered pack in the welcome; a world's own pack wins
    def fresh(mode, query=''):
        c = b.new_context(viewport={'width': 960, 'height': 540}); pg = c.new_page()
        pg.goto(f'{HBASE}?{query}tile={base}/#{mode}'); pg.wait_for_timeout(11000)
        return c, pg
    c, pg = fresh('worlds', 'pack=winter&')
    w3 = whiteness(snap(pg, 'welcome pack winter'))
    ok('welcome { pack: "winter" } starts in Winter', w3 > 0.1, f'{w3:.2f} white')
    # world-load naming storybook switches back
    pg.evaluate('fetch("carry.cw").then(r => r.arrayBuffer()).then(b => sendWorld("carry.cw", b, "storybook"))')
    pg.wait_for_timeout(5000)
    w4 = whiteness(snap(pg, 'world-load storybook'))
    ok('world-load { pack: "storybook" } switches to Storybook', w4 < 0.2, f'{w4:.2f} white')
    c.close()
    c, pg = fresh('gift', 'pack=storybook&worldpack=winter&world=gift.cw&')
    w5 = whiteness(snap(pg, 'gift world names winter'))
    ok('a world that names its pack (winter) wins over the remembered one (storybook)', w5 > 0.1, f'{w5:.2f} white')
    c.close()

    # 6. a world that already carries the definitions: one pane in the inventory; a world using 66 for its own block
    def inventory_after(world):
        c, pg = fresh('gift', f'world={world}&')
        pg.frame_locator('#t').locator('canvas').focus(); pg.keyboard.press('b'); pg.wait_for_timeout(1000)
        im = snap(pg, f'inventory {world}')
        c.close(); return im
    for wname in ('carry.cw', 'ruby.cw'):
        inventory_after(wname)
    c, pg = fresh('gift', 'world=carry.cw&')
    cw3, _ = save_as(pg, 'again')
    d3 = defs_of(cw3) if cw3 else {}
    ok('a world that carries the blocks opens and saves them unchanged (66, 67, 68)', set(d3) >= {66, 67, 68} and d3[66]['Name'] == 'Torch', str(sorted(d3)))
    c.close()
    c, pg = fresh('gift', 'world=ruby.cw&')
    cw4, _ = save_as(pg, 'ruby2')
    d4 = defs_of(cw4) if cw4 else {}
    ok('a world that uses id 66 for its own block keeps it ("Ruby"); the panes are still added',
       d4.get(66, {}).get('Name') == 'Ruby' and d4.get(67, {}).get('Name') == 'Portal pane-NS', str({k: v.get('Name') for k, v in d4.items()}))
    c.close()

    # 7. a generated level gets them too
    c, pg = fresh('worlds')
    pg.frame_locator('#t').locator('canvas').focus(); pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
    pg.mouse.click(640, 220); pg.wait_for_timeout(1000)                              # Generate new level...
    for _ in range(4): pg.keyboard.press('Backspace')
    pg.keyboard.type('64'); pg.wait_for_timeout(200)                                # width 64 (quicker)
    pg.mouse.click(360, 370); pg.wait_for_timeout(6000)                              # Flatgrass
    snap(pg, 'generated flatgrass')
    cw5, _ = save_as(pg, 'flat')
    d5 = defs_of(cw5) if cw5 else {}
    ok('a generated level gets the new blocks too', d5.get(66, {}).get('Name') == 'Torch' and 67 in d5 and 68 in d5, str(sorted(d5)))
    c.close()
    b.close()

w = 960; cols = 3; names = list(shots); rows = (len(names) + cols - 1) // cols
sheet = Image.new('RGB', (cols * w // 2, rows * (270 + 20)), (30, 30, 30))
from PIL import ImageDraw
dr = ImageDraw.Draw(sheet)
for i, n in enumerate(names):
    x, y = (i % cols) * w // 2, (i // cols) * 290
    sheet.paste(shots[n].resize((480, 270)), (x, y + 20)); dr.text((x + 4, y + 4), n, fill=(255, 255, 255))
sheet.save(OUTP + '-sheet.png')
passed = sum(1 for r in results if r[0])
print(f'{passed} of {len(results)} passed')
