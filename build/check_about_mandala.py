"""Mandala Blocks, stage 5: About and "Open in Raku" with the tile's own address, in Chromium.

Usage: python3 -I check_about_mandala.py TILE_DIR OUT_PREFIX
  - the tile on its own page: Walk in, the pause menu, About offers Raku in one line; Open in Raku opens Mandala Blocks'
    own Raku link (at://did:plc:6vxjigxrqizmbo56gojxico3/ing.dasl.masl/3n47l4ie3ksmy) in a new tab
  - framed without allow-popups: nothing opens, the typed address instead (three lines); Back returns to the pause menu
  - inside Raku (a name under tiles.lexicographer.space): no Raku line or button
The pictures (OUT_PREFIX-*.png) show the words; the typed lines name @thunderbird.cafe/3n47l4ie3ksmy (also checked in
the game file itself).
"""
import sys, os, io, http.server, threading, functools
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from serve_tile import start as serve_tile

TILE, OUTP = sys.argv[1:3]
URI = 'at://did:plc:6vxjigxrqizmbo56gojxico3/ing.dasl.masl/3n47l4ie3ksmy'
RAKU_LINK = 'https://raku.lexicographer.space/#t=' + URI.replace(':', '%3A').replace('/', '%2F') + '&a=0'
results = []
def ok(label, cond, extra=''):
    results.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + label + (f'  ({extra})' if extra else ''), flush=True)

wasm = open(os.path.join(TILE, 'static', 'ClassiCube.wasm.bin'), 'rb').read()
ok('the game names Mandala Blocks\' own address in the typed lines, not Thunderbird Blocks\'',
   b'@thunderbird.cafe/3n47l4ie3ksmy in the address box.' in wasm and b'3n3zem5m6qktq' not in wasm)

base, srv, _ = serve_tile(TILE)
port = base.rsplit(':', 1)[1]
hostdir = os.path.join(os.path.dirname(os.path.abspath(OUTP)), 'about-host')
os.makedirs(hostdir, exist_ok=True)
with open(os.path.join(hostdir, 'framed.html'), 'w') as f:
    f.write(f'<!doctype html><body style="margin:0"><iframe id="t" sandbox="allow-scripts allow-same-origin" '
            f'style="border:0;width:960px;height:540px" src="{base}/"></iframe></body>\n')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
hs = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=hostdir))
threading.Thread(target=hs.serve_forever, daemon=True).start()

ARGS = ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
        '--host-resolver-rules=MAP *.tiles.lexicographer.space 127.0.0.1']
def energy(im, y0, y1):
    g = np.asarray(im.convert('L'), float)[y0:y1, 200:760]
    return float(np.abs(np.diff(g, axis=1)).mean())
def snap(pg, name):
    b = pg.screenshot(); open(f'{OUTP}-{name}.png', 'wb').write(b); return Image.open(io.BytesIO(b)).convert('RGB')
LINE1, LINES23 = (321, 340), (340, 378)

with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    ctx = b.new_context(viewport={'width': 960, 'height': 540})
    ctx.add_init_script("(() => { const o = window.open; window.open = function (u, ...r) { window.__opened = String(u); return o.call(this, u, ...r); }; })()")
    opened = []
    ctx.route('https://raku.lexicographer.space/**', lambda r: (opened.append(r.request.url), r.abort()))
    def tileframe(pg):
        return pg.frames[1] if len(pg.frames) > 1 else pg.main_frame
    def about(pg, name):
        fr = tileframe(pg)
        for _ in range(60):
            if fr.evaluate('!!(window.Module && Module._Tile_TestRoll && Module._Tile_TestRoll(1))'): break
            pg.wait_for_timeout(500)
        pg.mouse.click(378, 490); pg.wait_for_timeout(2500)               # Walk in (the start)
        if pg.locator('#t').count(): pg.frame_locator('#t').locator('canvas').focus()
        pg.keyboard.press('Escape'); pg.wait_for_timeout(1000)
        pause = snap(pg, name + ' (pause)')
        pg.mouse.click(960 - 65, 540 - 25); pg.wait_for_timeout(1000)     # About
        return pause, snap(pg, name)

    pg = ctx.new_page(); pg.goto(base + '/'); pg.wait_for_timeout(12000)
    _, im = about(pg, 'about-own-page')
    ok('About (on its own page): offers Raku in one line', energy(im, *LINE1) > 15 and energy(im, *LINES23) < 10,
       f'{energy(im, *LINE1):.1f} / {energy(im, *LINES23):.1f}')
    pg.mouse.click(480 - 102, 540 - 45); pg.wait_for_timeout(1500)       # Open in Raku
    asked = pg.evaluate('window.__opened || null')
    ok('About: Open in Raku opens Mandala Blocks\' own Raku link in a new tab', asked == RAKU_LINK and len(opened) == 1 and len(ctx.pages) == 2,
       f'{asked}; {len(ctx.pages) - 1} new tab')
    for extra in ctx.pages[1:]: extra.close()
    pg.close()

    n0 = len(opened)
    pg = ctx.new_page(); pg.goto(f'http://127.0.0.1:{hs.server_address[1]}/framed.html'); pg.wait_for_timeout(12000)
    pause, _ = about(pg, 'about-framed')
    pg.mouse.click(480 - 102, 540 - 45); pg.wait_for_timeout(1500)
    im = snap(pg, 'about-popups-refused')
    ok('About (pop-ups refused): nothing opens', len(opened) == n0 and len(ctx.pages) == 1, str(opened[n0:]))
    ok('About (pop-ups refused): the typed address instead (three lines)', energy(im, *LINE1) > 15 and energy(im, *LINES23) > 15,
       f'{energy(im, *LINE1):.1f} / {energy(im, *LINES23):.1f}')
    pg.mouse.click(480, 540 - 45); pg.wait_for_timeout(900)
    im2 = snap(pg, 'about-back')
    d = float(np.abs(np.asarray(im2, float) - np.asarray(pause, float)).mean())
    ok('About (pop-ups refused): Back returns to the pause menu', d < 3, f'{d:.1f}')
    pg.close()

    pg = ctx.new_page(); pg.goto(f'http://abcdefghijklmnopqrst.tiles.lexicographer.space:{port}/'); pg.wait_for_timeout(12000)
    _, im = about(pg, 'about-in-raku')
    ok('About (a name under tiles.lexicographer.space, as in Raku): no Raku line or button',
       energy(im, *LINE1) < 10 and energy(im, *LINES23) < 10, f'{energy(im, *LINE1):.1f} / {energy(im, *LINES23):.1f}')
    pg.close(); b.close()

print(f'\n{sum(results)} of {len(results)} checks pass')
sys.exit(0 if all(results) else 1)
