"""Thunderbird Blocks: checks the tile folder on its own (no loader), as Robin's current loader's rules
would treat it, then through a test host on another origin speaking the draft "blocks" messages.

Usage: python3 -I check_blocks.py TILE_DIR ROBIN_CSP_FILE TEST_HOST_HTML OUT_PREFIX
  - every file within 10 MiB and the whole tile within 25 MiB, at most 256 files (@dasl/tile-loader 5.1.0's defaults)
  - served with the tile's own policy AND Robin's requiredCSP (both apply), every file labelled
    application/octet-stream (as appmosphe.re's Publish stores them)
  - starts in Soria Moria (the gold palace is on screen), no errors or policy refusals, no outside requests
  - the canvas: the screen's pixels and at least 640 x 360 to lay out in; pause menu and About at 960x540 (Raku's 16:9)
    and 600x720 (mu's portrait) at densities 1, 2 and 2.625, 480x270, 390x219; a simulated Android phone at 412x232
    and 412x494 (touch controls)
  - the save screen's note when no host keeps worlds (and none when the host does)
  - #offline, #gift (the host's world wins over Soria Moria), #worlds (Save level hands the world to the host),
    with its size and a poster: a JPEG of the view without the menu, the hotbar or the held block (round 7, stage 3);
    a world the host hands in (world-load) opens, and saving it again keeps its name and sends its size,
    #net (a relayed connection: net-open, then the Classic handshake 00 07; no dead "Quit game" when it drops)
  - this round (L1, L2, L4, L5): on a phone, the "..." menu has no Screenshot or Fullscreen (3 rows, not 4) and the
    walking pad sits 20 layout units above the hotbar (its lowest point about 97 units above the bottom; 83 before);
    About offers Raku (one line and Open in Raku), opens the tile's Raku link where pop-ups are allowed, shows the
    typed address where they're refused, and says nothing inside Raku (a welcome saying host: 'raku', or a name
    under tiles.lexicographer.space); with pointer lock refused, a plain mouse move doesn't turn the view, the
    right button places on release (not on press), a right drag turns and places nothing, and keeps turning past the
    box's edge; with pointer lock allowed, the right button places on press as in ClassiCube
  - version 4 (C1, C2), with a simulated standard controller: LT places and RT breaks (as in Minecraft); the right
    stick turns the view about a quarter faster than ClassiCube's own (0.35 for 0.4 s: about 70 pixels at
    960 x 540, 57 before)
  - round 7, music and sounds: nothing fetched or played before the first click; after it, all 59 of the tile's own
    sounds ready (none asked for the upstream way, /static/sounds/) and footsteps of its own while walking; the Music
    volume 60 by default; a piece starts after the wait (shortened for the check) and plays on; opening the menu fades
    it out within 2 s and it keeps its place; closing the menu fades it back in from the same spot; Options > Misc
    options has "Music: Both", and cycling it to Off stops the music and nothing starts; Folk plays only folk pieces,
    never the same one twice in a row; switching to Ambient lets the folk piece go and an ambient one comes
Usage: python3 -I check_blocks.py TILE_DIR ROBIN_CSP_FILE TEST_HOST_HTML OUT_PREFIX [WALLS.cw]
  (WALLS.cw: made by walls_world.py if not given)
"""
import sys, os, io, json, gzip, struct, threading, http.server, functools
import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from serve_tile import start as serve_tile

TILE, CSPF, HOSTHTML, OUTP = sys.argv[1:5]
WALLS = sys.argv[5] if len(sys.argv) > 5 else None
RAKU_LINK = 'https://raku.lexicographer.space/#t=at%3A%2F%2Fdid%3Aplc%3A6vxjigxrqizmbo56gojxico3%2Fing.dasl.masl%2F3n3zem5m6qktq&a=0'
ROBIN = open(CSPF).read().strip()
man = json.load(open(os.path.join(TILE, 'manifest.json')))
results = []
def ok(label, cond, extra=''):
    results.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + label + (f'  ({extra})' if extra else ''), flush=True)

# ---- sizes ----
sizes = {k: os.path.getsize(os.path.join(TILE, 'index.html' if k == '/' else k.lstrip('/'))) for k in man['resources']}
big = max(sizes.items(), key=lambda kv: kv[1])
ok('every file within 10 MiB', big[1] <= 10 * 1024 * 1024, f'largest {big[0]} {big[1]:,} bytes')
ok('the whole tile within 25 MiB', sum(sizes.values()) <= 25 * 1024 * 1024, f'{sum(sizes.values()):,} bytes')
ok('at most 256 files', len(sizes) <= 256, f'{len(sizes)} files')
ok('the record (manifest) within 1 MiB', len(json.dumps(man)) < 1024 * 1024, f'{len(json.dumps(man)):,} bytes')
# ---- the labels: nothing a sniffer would take for wasm, zip or gzip ----
for k in man['resources']:
    if k.endswith('.bin'):
        head = open(os.path.join(TILE, k.lstrip('/')), 'rb').read(8)
        ok(f'{k} starts with the label', head == b'TBLOCKS1')

base, srv, served = serve_tile(TILE, ROBIN, octet=True)

def gold(im, box=None):
    a = np.asarray(im.convert('RGB'), int)
    if box: a = a[box[1]:box[3], box[0]:box[2]]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return int(((r > 170) & (g > 130) & (b < 110) & (r - b > 80)).sum())

shots = {}
def snap(pg, name):
    im = Image.open(io.BytesIO(pg.screenshot())).convert('RGB'); shots[name] = im; return im

ARGS = ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    # ---- 1. on its own, four shapes ----
    UA = 'Mozilla/5.0 (Linux; Android 14; SM-S921B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36'
    for W, H, dpr, phone in [(960, 540, 1, False), (960, 540, 2, False), (600, 720, 1, False), (600, 720, 2.625, False),
                             (480, 270, 1, False), (390, 219, 1, False), (412, 232, 2.625, True), (412, 494, 2.625, True)]:
        opts = {'viewport': {'width': W, 'height': H}, 'device_scale_factor': dpr}
        if phone: opts.update(is_mobile=True, has_touch=True, user_agent=UA)
        ctx = b.new_context(**opts); pg = ctx.new_page(); logs, reqs = [], []
        pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}'))
        pg.on('pageerror', lambda e: logs.append(f'pageerror: {e}'))
        pg.on('request', lambda r: reqs.append(r.url))
        tag = f'{W}x{H}@{dpr}' + (' phone' if phone else '')
        pg.goto(base + '/'); pg.wait_for_timeout((40000 if H > 400 else 15000) if phone or dpr > 1 else 8000)   # software drawing in the sandbox: big canvases are slow
        cw, chh = pg.evaluate("[document.getElementById('canvas').width, document.getElementById('canvas').height]")
        k = max(1, 640 / W, 360 / H)
        ok(f'{tag}: the canvas has the screen\'s pixels and at least 640 x 360 to lay out in',
           abs(cw - round(W * dpr * k)) <= 2 and cw / dpr >= 639 and chh / dpr >= 359, f'canvas {cw} x {chh}')
        im = snap(pg, f'{tag} start')
        g = gold(im, (0, 0, im.width, int(im.height * 0.6)))   # the screenshot has the screen's pixels
        ok(f'{tag}: starts in Soria Moria (the palace is on screen)', g > 15, f'{g} gold pixels')
        ok(f'{tag}: the picture fills the box', np.asarray(im).std() > 15)
        if phone:
            # L4: the walking pad's lowest point (the bottom wedge's chevron, the brightest thing low on the left)
            # (white: all three channels high; the hotbar's cream selection frame is not)
            a = np.asarray(im.convert('RGB'), int).min(axis=2); Hs = a.shape[0]
            ys = np.where(a[Hs // 2:, :a.shape[1] // 3] > 220)[0]
            units = (Hs - (ys.max() + Hs // 2)) / dpr * k if len(ys) else 0
            want, was = {494: (97.6, 82.8), 232: (75.1, 60.3)}[H]    # measured: this build, and ClassiCube's own place
            ok(f'{tag}: the walking pad sits 15 layout units higher (its lowest point {want} units above the bottom; {was} before)',
               abs(units - want) <= 3, f'{units:.1f} units')
            if H > 400:
                # L2: the "..." button at the top centre opens the menu: Chat and Fog, Controls, Main menu (3 rows, was 4)
                pg.touchscreen.tap(W / 2, 30 / k); pg.wait_for_timeout(4000)
                mi = snap(pg, f'{tag} ... menu')
                c = np.asarray(mi, float); x = int(c.shape[1] * 0.35); col = c[:, x - 3:x + 3].mean(axis=1)
                btn = (col[:, 2] - col[:, 0] > 15) & (col.mean(axis=1) > 95)
                rows, y, Hs = [], int(c.shape[0] * 0.35), c.shape[0]
                while y < int(Hs * 0.75):
                    if btn[y]:
                        y0 = y
                        while y < Hs and btn[y]: y += 1
                        if y - y0 > 20:
                            if rows and y0 - rows[-1][1] <= 12: rows[-1] = (rows[-1][0], y)
                            else: rows.append((y0, y))
                    y += 1
                ok(f'{tag}: the "..." menu has no Screenshot or Fullscreen (3 rows of buttons, was 4)', len(rows) == 3, str(rows))
        if not phone:
            # the menus are laid out in W*k x H*k "layout pixels"; a click at layout point (x, y) is at (x/k, y/k)
            pg.keyboard.press('Escape'); pg.wait_for_timeout(1000); snap(pg, f'{tag} pause')
            LW, LH = W * k, H * k
            narrow = LW < 660 and LH >= 440
            pg.mouse.click((LW - 65) / k, (25 if narrow else LH - 25) / k); pg.wait_for_timeout(1000)
            snap(pg, f'{tag} About')
            if W == 960 and dpr == 1:
                pg.mouse.click(W / 2 + 102, H - 45); pg.wait_for_timeout(900)      # Back (right of Open in Raku)
                snap(pg, f'{tag} back from About')
        # ClassiCube's own touch handlers on a phone (the old build logs it too, on any tap): not ours
        UPSTREAM = ('Unable to preventDefault inside passive event listener',)
        errs = [l for l in logs if (l.startswith(('error', 'pageerror')) or 'Refused' in l or 'Content Security Policy' in l)
                and not any(u in l for u in UPSTREAM)]
        ok(f'{tag}: no errors or policy refusals', not errs, '; '.join(errs[:3])[:300])
        outside = [u for u in reqs if not u.startswith((base, 'blob:', 'data:'))]
        ok(f'{tag}: no outside requests', not outside, ', '.join(outside[:3]))
        ctx.close()
    paths = sorted({u[len(base):] for u in [base + s for s in served]})
    want = sorted({'/', '/tile-host.js', '/ClassiCube.js', '/static/ClassiCube.wasm.bin', '/static/packs/storybook.zip.bin', '/static/packs/winter.zip.bin',
                   '/static/packs/mandala.zip.bin',   # (version 9: every blocks tile carries every pack, MT6)
                   '/static/soria-moria.cw.bin',
                   '/static/sounds.bin'} | {f'/static/music/{k}-{i}.ogg.bin' for k in ('folk', 'ambient') for i in (1, 2, 3)})
    ok('only the tile\'s own files requested', set(p.split('?')[0] for p in served) <= set(want) | {'/index.html'},
       str(sorted(set(served)))[:300])

    # ---- 2. through a test host on another origin ----
    hostdir = os.path.join(os.path.dirname(OUTP) or '.', 'testhost'); os.makedirs(hostdir, exist_ok=True)
    open(os.path.join(hostdir, 'index.html'), 'w').write(open(HOSTHTML).read())
    # a small, plain gift world: flat grass, no palace
    Wd, Hd, Ld = 64, 32, 64
    blocks = np.zeros((Hd, Ld, Wd), np.uint8); blocks[0] = 7; blocks[1:12] = 3; blocks[12] = 2
    def nm(n): e = n.encode(); return struct.pack('>H', len(e)) + e
    nbt = (b'\x0a' + nm('ClassicWorld') + b'\x01' + nm('FormatVersion') + b'\x01'
           + b'\x07' + nm('UUID') + struct.pack('>i', 16) + bytes(16)
           + b'\x02' + nm('X') + struct.pack('>h', Wd) + b'\x02' + nm('Y') + struct.pack('>h', Hd) + b'\x02' + nm('Z') + struct.pack('>h', Ld)
           + b'\x0a' + nm('Spawn') + b'\x02' + nm('X') + struct.pack('>h', 32) + b'\x02' + nm('Y') + struct.pack('>h', 14)
           + b'\x02' + nm('Z') + struct.pack('>h', 32) + b'\x00'
           + b'\x07' + nm('BlockArray') + struct.pack('>i', blocks.size) + blocks.tobytes() + b'\x00')
    open(os.path.join(hostdir, 'gift.cw'), 'wb').write(gzip.compress(nbt))
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    hs = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=hostdir))
    threading.Thread(target=hs.serve_forever, daemon=True).start()
    hbase = f'http://localhost:{hs.server_address[1]}/index.html?tile=' + base + '/'
    def hostpage(mode):
        pg = b.new_page(viewport={'width': 960, 'height': 540}); logs = []
        pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}'))
        pg.goto(hbase + '#' + mode); pg.wait_for_timeout(9000)
        return pg, logs
    def kinds(pg): return [e['kind'] for e in pg.evaluate('hostLog')]

    pg, logs = hostpage('offline')
    ok('#offline: the tile says hello in the loaders\' envelope', kinds(pg)[:1] == ['hello'], str(kinds(pg)))
    im = snap(pg, 'host #offline'); ok('#offline: starts in Soria Moria', gold(im, (0, 0, 960, 330)) > 15)
    pg.close()

    pg, logs = hostpage('offline')
    pg.frame_locator('#t').locator('canvas').focus(); pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
    pg.mouse.click(640, 320); pg.wait_for_timeout(1000)
    im = snap(pg, 'host #offline save screen')
    note_band = np.asarray(im.convert('L'), float)[176:218, 240:720]
    ok('#offline: the save screen says a save lasts this visit only', note_band.std() > 25, f'band std {note_band.std():.1f}')
    pg.close()

    pg, logs = hostpage('gift')
    im = snap(pg, 'host #gift')
    ok('#gift: the host\'s world wins (no palace; flat grass)', gold(im, (0, 0, 960, 330)) < 5, f'{gold(im)} gold pixels')
    pg.close()

    pg, logs = hostpage('worlds')
    fr = pg.frame_locator('#t')
    fr.locator('canvas').focus()          # focus without a click (a click would capture the mouse, and Escape would only release it)
    view = snap(pg, 'host #worlds view')  # the view, with the hotbar and the held block, before any menu
    pg.keyboard.press('Escape'); pg.wait_for_timeout(1000)
    pg.mouse.click(480 + 160, 270 + 50); pg.wait_for_timeout(1000)                # Save level...
    im = snap(pg, 'host #worlds save screen')
    note_band = np.asarray(im.convert('L'), float)[176:218, 240:720]       # where the two note lines go
    ok('#worlds: no "this visit only" note when the host keeps worlds', note_band.std() < 25, f'band std {note_band.std():.1f}')
    for _ in range(20): pg.keyboard.press('Backspace')
    pg.keyboard.type('hilltop'); pg.wait_for_timeout(300)
    pg.mouse.click(480, 290); pg.wait_for_timeout(3000)                            # Save
    snap(pg, 'host #worlds after saving')
    saved = pg.evaluate('Object.fromEntries(Object.entries(savedWorlds).map(([k, v]) => [k, v.byteLength]))')
    ok('#worlds: Save level hands the world to the host', any(k.startswith('hilltop') for k in saved), str(saved))
    if saved:
        name = [k for k in saved if k.startswith('hilltop')][0]
        head = pg.evaluate(f'Array.from(new Uint8Array(savedWorlds["{name}"]).slice(0, 2))')
        ok('#worlds: the saved world is a gzip .cw', head == [0x1f, 0x8b], str(head))
        # round 7, stage 3: the world's size and a poster of the view go with it
        meta = pg.evaluate(f'(() => {{ const m = savedMeta["{name}"]; const p = m.poster; return {{ size: m.size,'
                           f' poster: p && {{ type: p.type, width: p.width, height: p.height, len: p.bytes.byteLength,'
                           f' bytes: Array.from(new Uint8Array(p.bytes)) }} }}; }})()')
        ok('#worlds: world-saved carries the world\'s size (Soria Moria: 320 x 96 x 320)', meta['size'] == {'x': 320, 'y': 96, 'z': 320}, str(meta['size']))
        pst = meta['poster']
        ok('#worlds: world-saved carries a poster, a JPEG', bool(pst) and pst['type'] == 'image/jpeg' and pst['bytes'][:3] == [0xff, 0xd8, 0xff],
           str(pst and {k: pst[k] for k in ('type', 'width', 'height', 'len')}))
        if pst:
            pim = Image.open(io.BytesIO(bytes(pst['bytes']))).convert('RGB'); shots['host #worlds poster'] = pim
            ok('#worlds: the poster is the box\'s shape, at most 1200 a side, under 900 KB, its stated size',
               pim.size == (pst['width'], pst['height']) and max(pim.size) <= 1200 and pst['len'] <= 900000
               and abs(pim.size[0] / pim.size[1] - 960 / 540) < 0.01, f"{pim.size}, {pst['len']:,} bytes")
            pv = np.asarray(pim.resize((960, 540)), float)
            dv = np.abs(pv - np.asarray(view, float)).mean(); dm = np.abs(pv - np.asarray(im, float)).mean()
            ok('#worlds: the poster is the view, not the save screen (much nearer the view before the menu)', dv < 15 and dm > 2 * dv,
               f'from the view {dv:.1f}, from the save screen {dm:.1f}')
            ok('#worlds: the poster shows Soria Moria (the palace)', gold(pim.resize((960, 540)), (0, 0, 960, 330)) > 15)
            # the hotbar (bottom centre in the view) and the held block (bottom right) are not in it
            hb = (330, 495, 630, 540); hr = (760, 360, 960, 540)
            def region(a, bx): return np.asarray(a.crop(bx), float)
            ok('#worlds: no hotbar or held block in the poster (those corners differ from the view)',
               np.abs(region(pim.resize((960, 540)), hb) - region(view, hb)).mean() > dv and
               np.abs(region(pim.resize((960, 540)), hr) - region(view, hr)).mean() > dv,
               f"hotbar {np.abs(region(pim.resize((960, 540)), hb) - region(view, hb)).mean():.1f}, held {np.abs(region(pim.resize((960, 540)), hr) - region(view, hr)).mean():.1f}")
        # world-load: the host hands a world in; the game loads it; saving again offers its name, and sends its size
        pg.keyboard.press('Escape'); pg.wait_for_timeout(800)
        pg.evaluate("fetch('gift.cw').then(r => r.arrayBuffer()).then(b => sendWorld('gift.cw', b))"); pg.wait_for_timeout(4000)
        im2 = snap(pg, 'host #worlds after world-load')
        ok('#worlds: world-load opens the host\'s world (no palace; flat grass)', gold(im2, (0, 0, 960, 330)) < 5, f'{gold(im2)} gold pixels')
        fr.locator('canvas').focus(); pg.keyboard.press('Escape'); pg.wait_for_timeout(1000)
        pg.mouse.click(480 + 160, 270 + 50); pg.wait_for_timeout(1000)            # Save level... (the name box says "gift")
        pg.mouse.click(480, 290); pg.wait_for_timeout(800)                         # Save (the file is there: "Overwrite existing?")
        pg.mouse.click(480, 290); pg.wait_for_timeout(3000)                        # Overwrite
        snap(pg, 'host #worlds after saving the loaded world')
        m2 = pg.evaluate('savedMeta["gift.cw"] ? { size: savedMeta["gift.cw"].size, poster: !!savedMeta["gift.cw"].poster } : null')
        ok('#worlds: saving a loaded world again keeps its name and sends its size (64 x 32 x 64) and a poster',
           bool(m2) and m2['size'] == {'x': 64, 'y': 32, 'z': 64} and m2['poster'], str(m2))
    pg.close()

    pg, logs = hostpage('net')
    pg.wait_for_timeout(2000)
    log = pg.evaluate('hostLog')
    opened = [e for e in log if e['kind'] == 'net-open']; sent = [e for e in log if e['kind'] == 'net-send']
    ok('#net: the tile asks the host to open the connection', bool(opened), str(opened[:1]))
    ok('#net: then sends the Classic handshake (00 07)', bool(sent) and sent[0].get('head', [])[:2] == [0, 7], str(sent[:1]))
    pg.wait_for_timeout(4000)
    im = snap(pg, 'host #net dropped')
    a = np.asarray(im, float); r, g = a[..., 0].mean(), a[..., 1].mean()
    ok('#net: when the host closes it, the game says Disconnected (its red screen)', r > g * 1.4, f'red {r:.0f}, green {g:.0f}')
    pg.close()
    b.close()

    # ---- 3. this round: Play in Raku (L5) and drag to look (L1) ----
    # (a separate browser: Raku's tile names, tiles.lexicographer.space, point at this machine)
    port = base.rsplit(':', 1)[1]
    b = p.chromium.launch(args=ARGS + ['--host-resolver-rules=MAP *.tiles.lexicographer.space 127.0.0.1'])
    ctx = b.new_context(viewport={'width': 960, 'height': 540})
    # what the page hands window.open (a request leaves out the part after #, so record it here too)
    ctx.add_init_script("(() => { const o = window.open; window.open = function (u, ...r) { window.__opened = String(u); return o.call(this, u, ...r); }; })()")
    opened = []
    ctx.route('https://raku.lexicographer.space/**', lambda r: (opened.append(r.request.url), r.abort()))
    def energy(im, y0, y1):   # how much text is in a band (side-to-side changes), at 960 x 540
        g = np.asarray(im.convert('L'), float)[y0:y1, 200:760]
        return float(np.abs(np.diff(g, axis=1)).mean())
    def about(pg, name):
        if pg.locator('#t').count(): pg.frame_locator('#t').locator('canvas').focus()
        pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
        pauses.append(np.asarray(pg.screenshot and Image.open(io.BytesIO(pg.screenshot())).convert('RGB'), float))
        pg.mouse.click(960 - 65, 540 - 25); pg.wait_for_timeout(1000)
        return snap(pg, name)
    pauses = []
    LINE1, LINES23 = (321, 340), (340, 378)      # the Raku line, then the typed address's other two lines
    hb = f'http://localhost:{hs.server_address[1]}/index.html?tile=' + base + '/#'
    hs2 = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=hostdir))
    threading.Thread(target=hs2.serve_forever, daemon=True).start()

    pg = ctx.new_page(); pg.goto(base + '/'); pg.wait_for_timeout(9000)
    im = about(pg, 'About offers Raku')
    ok('About (on its own page): offers Raku in one line', energy(im, *LINE1) > 15 and energy(im, *LINES23) < 10,
       f'{energy(im, *LINE1):.1f} / {energy(im, *LINES23):.1f}')
    pg.mouse.click(480 - 102, 540 - 45); pg.wait_for_timeout(1500)                 # Open in Raku
    asked = pg.evaluate('window.__opened || null')
    ok('About: Open in Raku opens the tile\'s Raku link in a new tab', asked == RAKU_LINK and len(opened) == 1 and len(ctx.pages) == 2,
       f'{asked}; {len(ctx.pages) - 1} new tab')
    for extra in ctx.pages[1:]: extra.close()
    pg.close()

    n0 = len(opened)
    pg = ctx.new_page(); pg.goto(hb + 'offline'); pg.wait_for_timeout(9000)      # the test host's frame: no allow-popups
    about(pg, 'About before Open, pop-ups refused')
    pg.mouse.click(480 - 102, 540 - 45); pg.wait_for_timeout(1500)
    im = snap(pg, 'About, pop-ups refused')
    ok('About (pop-ups refused): nothing opens', len(opened) == n0 and len(ctx.pages) == 1, str(opened[n0:]))
    ok('About (pop-ups refused): the typed address instead (three lines)', energy(im, *LINE1) > 15 and energy(im, *LINES23) > 15,
       f'{energy(im, *LINE1):.1f} / {energy(im, *LINES23):.1f}')
    pg.mouse.click(480, 540 - 45); pg.wait_for_timeout(900)                         # Back, centred again
    im2 = snap(pg, 'back to the pause menu')
    back_d = float(np.abs(np.asarray(im2, float) - pauses[-1]).mean())
    ok('About (pop-ups refused): Back, centred, returns to the pause menu', back_d < 3, f'{back_d:.1f} from the pause menu')
    pg.close()

    pg = ctx.new_page(); pg.goto(hb + 'raku'); pg.wait_for_timeout(9000)
    im = about(pg, 'About in Raku (welcome)')
    ok('About (a welcome saying host: raku): no Raku line or button', energy(im, *LINE1) < 10 and energy(im, *LINES23) < 10,
       f'{energy(im, *LINE1):.1f} / {energy(im, *LINES23):.1f}')
    pg.close()

    pg = ctx.new_page(); pg.goto(f'http://abcdefghijklmnopqrst.tiles.lexicographer.space:{port}/'); pg.wait_for_timeout(9000)
    im = about(pg, 'About in Raku (its tile name)')
    ok('About (a name under tiles.lexicographer.space, as Raku\'s loading server gives): no Raku line or button',
       energy(im, *LINE1) < 10 and energy(im, *LINES23) < 10, f'{energy(im, *LINE1):.1f} / {energy(im, *LINES23):.1f}')
    pg.close()
    ctx.close()

    # drag to look: a ring of stone walls around the spawn, so the crosshair rests on a wall; the frame is
    # 960 x 540 at the top left of a larger page, so a drag can leave the box
    wallsfile = os.path.join(hostdir, 'walls.cw')
    if WALLS: open(wallsfile, 'wb').write(open(WALLS, 'rb').read())
    else:
        import subprocess; subprocess.run([sys.executable, '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'walls_world.py'), wallsfile], check=True)
    def mean_d(a, bb, box=None):
        if box: a = a[box[1]:box[3], box[0]:box[2]]; bb = bb[box[1]:box[3], box[0]:box[2]]
        return float(np.abs(a - bb).mean())
    def arr(pg): return np.asarray(Image.open(io.BytesIO(pg.screenshot(clip={'x': 0, 'y': 0, 'width': 960, 'height': 540}, timeout=90000))).convert('RGB'), float)
    CENTRE = (380, 170, 580, 370)
    def walls_page(allow):
        pg = b.new_page(viewport={'width': 1200, 'height': 700})
        pg.goto(f'http://localhost:{hs2.server_address[1]}/index.html?allow={allow}&world=walls.cw&tile={base}/#gift')
        pg.mouse.move(480, 270); pg.wait_for_timeout(9000)
        pg.frame_locator('#t').locator('canvas').focus(); pg.keyboard.press('3'); pg.wait_for_timeout(500)   # bricks
        return pg

    pg = walls_page('allow-scripts allow-same-origin')
    a0 = arr(pg)
    pg.mouse.move(620, 300, steps=8); pg.wait_for_timeout(500); a1 = arr(pg)
    ok('pointer lock refused: a plain mouse move doesn\'t turn the view', mean_d(a0, a1) < 1, f'{mean_d(a0, a1):.1f}')
    pg.mouse.move(480, 270, steps=8); pg.wait_for_timeout(400); a1 = arr(pg)
    pg.mouse.down(button='right'); pg.wait_for_timeout(500); a2 = arr(pg)
    ok('pointer lock refused: pressing the right button doesn\'t place yet', mean_d(a1, a2, CENTRE) < 1, f'{mean_d(a1, a2, CENTRE):.1f}')
    pg.mouse.up(button='right'); pg.wait_for_timeout(600); a3 = arr(pg)
    shots['right click places on release'] = Image.fromarray(a3.astype(np.uint8))
    ok('pointer lock refused: releasing it places a block (a right click still places)', mean_d(a2, a3, CENTRE) > 10, f'{mean_d(a2, a3, CENTRE):.1f}')
    pg.mouse.down(button='right'); pg.mouse.move(700, 270, steps=10); pg.wait_for_timeout(400); a4 = arr(pg)
    ok('pointer lock refused: dragging with the right button turns the view', mean_d(a3, a4) > 5, f'{mean_d(a3, a4):.1f}')
    pg.mouse.up(button='right'); pg.wait_for_timeout(600); a5 = arr(pg)
    ok('pointer lock refused: letting go after a drag places nothing', mean_d(a4, a5, CENTRE) < 1, f'{mean_d(a4, a5, CENTRE):.1f}')
    # past the box's edge: out to x = 1150 (outside the 960-wide frame) and let go there, then the same distance
    # back inside the box: the view comes back only if the moves outside the box counted
    pg.mouse.move(400, 270); pg.wait_for_timeout(300); b0 = arr(pg)
    pg.mouse.down(button='right'); pg.mouse.move(1150, 270, steps=25); pg.mouse.up(button='right'); pg.wait_for_timeout(500)
    pg.mouse.move(900, 270); pg.wait_for_timeout(300)
    pg.mouse.down(button='right'); pg.mouse.move(150, 270, steps=25); pg.mouse.up(button='right'); pg.wait_for_timeout(600)
    b1 = arr(pg); shots['after a drag out and back'] = Image.fromarray(b1.astype(np.uint8))
    ok('pointer lock refused: a drag keeps turning past the box\'s edge (out and back again gives the same view)',
       mean_d(b0, b1) < 4, f'{mean_d(b0, b1):.1f}')
    pg.close()

    pg = walls_page('allow-scripts allow-same-origin allow-pointer-lock')
    pg.mouse.click(480, 270); pg.wait_for_timeout(800)                      # a click asks for pointer lock
    locked = pg.frame_locator('#t').locator('canvas').evaluate('c => document.pointerLockElement === c')
    a1 = arr(pg)
    pg.mouse.down(button='right'); pg.wait_for_timeout(500); a2 = arr(pg); pg.mouse.up(button='right')
    ok('pointer lock allowed: the game takes it, and the right button places on press (as in ClassiCube)',
       locked and mean_d(a1, a2, CENTRE) > 10, f'locked {locked}, {mean_d(a1, a2, CENTRE):.1f}')
    pg.close()

    # ---- 4. a controller (version 4): a simulated standard pad in place of the browser's list ----
    PAD = """(() => {
      const pad = { id: 'Test pad (STANDARD GAMEPAD)', index: 0, connected: true, mapping: 'standard', timestamp: 1,
        buttons: Array.from({ length: 17 }, () => ({ pressed: false, touched: false, value: 0 })), axes: [0, 0, 0, 0] };
      navigator.getGamepads = () => [pad, null, null, null];
      window.__padButton = (i, on) => { pad.buttons[i] = { pressed: on, touched: on, value: on ? 1 : 0 }; pad.timestamp++; };
      window.__padAxis = (i, v) => { pad.axes[i] = v; pad.timestamp++; };
    })();"""
    def red(a):   # brick-red pixels round the crosshair
        c = a[170:370, 380:580]; return int(((c[..., 0] > 140) & (c[..., 0] - c[..., 2] > 60)).sum())
    pctx = b.new_context(viewport={'width': 960, 'height': 540}); pctx.add_init_script(PAD)
    pg = pctx.new_page()
    pg.goto(f'http://localhost:{hs2.server_address[1]}/index.html?allow=allow-scripts allow-same-origin&world=walls.cw&tile={base}/#gift')
    pg.mouse.move(480, 270); pg.wait_for_timeout(9000)
    pg.frame_locator('#t').locator('canvas').focus(); pg.keyboard.press('3'); pg.wait_for_timeout(400)   # bricks
    tf = [f for f in pg.frames if f != pg.main_frame][0]
    def press(i):
        tf.evaluate(f'__padButton({i}, true)'); pg.wait_for_timeout(250); tf.evaluate(f'__padButton({i}, false)'); pg.wait_for_timeout(700)
    press(0); pg.wait_for_timeout(800)                                    # A (a jump) wakes the pad
    def arr2(): return np.asarray(Image.open(io.BytesIO(pg.screenshot(timeout=90000))).convert('RGB'), float)
    r0 = red(arr2()); press(6); a = arr2(); r1 = red(a); shots['controller: LT placed a brick'] = Image.fromarray(a.astype(np.uint8))
    ok('controller: LT places a block (as in Minecraft)', r0 < 50 and r1 > 1000, f'brick pixels {r0} -> {r1}')
    press(7); r2 = red(arr2())
    ok('controller: RT breaks a block (as in Minecraft)', r1 > 1000 and r2 < 50, f'brick pixels {r1} -> {r2}')
    pg.close()
    pg = pctx.new_page(); pg.goto(base + '/'); pg.mouse.move(480, 270); pg.wait_for_timeout(9000)
    pg.locator('canvas').focus()
    pg.evaluate('__padButton(0, true)'); pg.wait_for_timeout(200); pg.evaluate('__padButton(0, false)'); pg.wait_for_timeout(1500)
    def grey(): return np.asarray(Image.open(io.BytesIO(pg.screenshot(timeout=90000))).convert('L'), float)
    def hshift(a, c):   # how far the picture moved sideways (a band of the hills; the crosshair and hotbar left out)
        A = a[180:330, 200:760]
        return min(range(-200, 201), key=lambda d: float(np.abs(A - c[180:330, 200 + d:760 + d]).mean()))
    turns = []
    for _ in range(4):
        g0 = grey(); pg.evaluate('__padAxis(2, 0.35)'); pg.wait_for_timeout(400); pg.evaluate('__padAxis(2, 0)'); pg.wait_for_timeout(500)
        turns.append(abs(hshift(g0, grey())))
        pg.evaluate('__padAxis(2, -0.35)'); pg.wait_for_timeout(400); pg.evaluate('__padAxis(2, 0)'); pg.wait_for_timeout(500)
    med = sorted(turns)[len(turns) // 2]
    ok('controller: the right stick turns the view a quarter faster (about 70 pixels; 57 before)', 63 <= med <= 82, f'{turns}')
    pctx.close()

    # ---- 5. round 7: music and sounds ----
    HOOK = """(() => { window.__played = []; const o = AudioBufferSourceNode.prototype.start;
      AudioBufferSourceNode.prototype.start = function (...a) {
        const A = window.AUDIO; let n = '?';
        if (A) for (const k in A.buffers) if (A.buffers[k] === this.buffer) n = k;
        window.__played.push(n); return o.apply(this, a); }; })()"""
    mctx = b.new_context(viewport={'width': 960, 'height': 540}); mctx.add_init_script(HOOK)
    pg = mctx.new_page(); n0 = len(served); mlogs = []
    pg.on('console', lambda m: mlogs.append(f'{m.type}: {m.text}')); pg.on('pageerror', lambda e: mlogs.append(f'pageerror: {e}'))
    pg.goto(base + '/'); pg.wait_for_timeout(9000)
    def st(): return pg.evaluate('Module.tileMusic.state()')
    def wait_piece(cond, secs):
        for _ in range(int(secs * 4)):
            s = st()
            if s['piece'] and cond(s['piece']): return s['piece']
            pg.wait_for_timeout(250)
        return None
    s0 = st(); early = [u for u in served[n0:] if '/music/' in u or 'sounds.bin' in u]
    ok('music: nothing before the first click (no music or sounds fetched, nothing playing)',
       not early and not s0['unlocked'] and s0['piece'] is None, f'{early} {s0}')
    pg.mouse.click(480, 270); pg.wait_for_timeout(2000)
    s1 = st()
    ok('music: the first click readies sound', s1['unlocked'])
    ok('music: the Music volume is 60 by default', abs(s1['volume'] - 0.6) < 1e-6, str(s1['volume']))
    nb = pg.evaluate('window.AUDIO ? Object.keys(AUDIO.buffers).length : 0')
    ok('sounds: all 59 of the tile\'s own sounds ready after the first click', nb == 59, f'{nb}')
    pg.evaluate('Module._Tile_MusicTestTimes(1, 2, 3, 4)')          # 20-40 s and 2-7 min, shortened for the check
    pc = wait_piece(lambda q: q['state'] == 'playing', 12)
    ok('music: a piece starts after the wait (20 to 40 s; shortened here)', bool(pc), str(pc))
    if pc:
        pg.wait_for_timeout(1500); p2 = st()['piece']
        ok('music: it plays on', p2['state'] == 'playing' and p2['position'] > pc['position'] + 1.0, f"{pc['position']:.2f} -> {p2['position']:.2f}")
    pg.keyboard.down('w'); pg.wait_for_timeout(2500); pg.keyboard.up('w'); pg.wait_for_timeout(400)
    played = pg.evaluate('window.__played')
    steps = [n for n in played if n.startswith('step_')]
    ok('sounds: footsteps of the tile\'s own while walking', bool(steps), ', '.join(steps[:6]))
    ok('sounds: none asked for the upstream way (/static/sounds/)', not any('/static/sounds/' in u for u in served))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(2600)
    s = st()['piece']
    ok('music: opening the menu fades it out within 2 s', s and s['state'] == 'paused' and s['fade'] < 0.01, str(s))
    held = s['position'] if s else -1
    pg.wait_for_timeout(2000); s = st()['piece']
    ok('music: it keeps its place while paused', s and abs(s['position'] - held) < 0.01, f"{held:.2f} -> {s['position'] if s else None}")
    pg.keyboard.press('Escape'); pg.wait_for_timeout(600); s = st()['piece']
    ok('music: closing the menu fades it back in from the same spot', s and s['state'] == 'playing' and abs(s['position'] - held) < 1.2
       and 0 < s['fade'] < 1, str(s))
    pg.wait_for_timeout(2000); s = st()['piece']
    ok('music: back to full after the fade', s and s['fade'] > 0.99, str(s))
    # Options > Misc options: "Music: Both", cycled to Off (Both, Folk, Ambient, Off)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
    pg.mouse.click(320, 220); pg.wait_for_timeout(1000)                # Options...
    pg.mouse.click(320, 170); pg.wait_for_timeout(1200)                # Misc options...
    im = snap(pg, 'Misc options with Music')
    band = np.asarray(im.convert('L'), float)[305:335, 180:460]
    ok('the Misc options screen has the Music choice (left column, under Sounds volume)', band.std() > 20, f'band std {band.std():.1f}')
    for _ in range(3): pg.mouse.click(320, 320); pg.wait_for_timeout(500)
    snap(pg, 'Misc options with Music Off')
    for _ in range(4):                                                  # back out of the menus to the game
        if not st()['paused']: break
        pg.keyboard.press('Escape'); pg.wait_for_timeout(700)
    pg.wait_for_timeout(6000); s = st()
    ok('music: Music: Off stops it, and nothing starts (back in the game)', not s['paused'] and (not s['piece'] or s['piece']['state'] == 'done'), str(s))
    # Folk only, never the same piece twice in a row (each piece let go early so the next comes)
    pg.evaluate('Module._Tile_MusicSetChoice(1)')
    seq = []
    for i in range(6):
        q = wait_piece(lambda q: q['state'] == 'playing' and (not seq or q != seq[-1][2]), 12)
        if not q: break
        seq.append((q['kind'], q['index'], q))
        pg.evaluate('Module.tileMusic.stop()'); pg.wait_for_timeout(300)
    kinds_seen = [k for k, _, _ in seq]; order = [(k, i) for k, i, _ in seq]
    ok('music: Folk plays only folk pieces', len(seq) == 6 and set(kinds_seen) == {1}, str(order))
    ok('music: never the same piece twice in a row', all(order[i] != order[i + 1] for i in range(len(order) - 1)), str(order))
    q = wait_piece(lambda q: q['state'] == 'playing', 12)
    pg.evaluate('Module._Tile_MusicSetChoice(2)')
    q2 = wait_piece(lambda q: q['state'] == 'playing' and q['kind'] == 2, 12)
    ok('music: switching to Ambient lets the folk piece go and an ambient one comes', bool(q and q['kind'] == 1 and q2), f'{q} -> {q2}')
    merrs = [l for l in mlogs if l.startswith(('error', 'pageerror')) or 'Refused' in l]
    ok('music and sounds: no errors or policy refusals', not merrs, '; '.join(merrs[:3])[:300])
    mctx.close()
    b.close()
    hs2.shutdown()
srv.shutdown(); hs.shutdown()

names = list(shots); tw = 320
rows = []
for n in names:
    im = shots[n]; th = int(tw * im.height / im.width); t = im.resize((tw, th)); ImageDraw.Draw(t).text((5, 5), n, fill=(255, 255, 0)); rows.append(t)
cols = 4; H = max(r.height for r in rows)
S = Image.new('RGB', (tw * cols + 6 * (cols - 1), (H + 6) * ((len(rows) + cols - 1) // cols)), (40, 40, 40))
for i, t in enumerate(rows): S.paste(t, ((i % cols) * (tw + 6), (i // cols) * (H + 6)))
S.save(OUTP + '-sheet.png')
for n in names: shots[n].save(OUTP + '-' + n.replace(' ', '_').replace('#', '').replace('\'', '') + '.png')
print(f'{sum(results)} of {len(results)} passed')
