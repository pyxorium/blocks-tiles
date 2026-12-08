"""Round 8 look round: screenshots of test tiles (a copy of version 5's tile with another pack, another world and
Fancy lighting on first visit). Usage: R8_WORK=… python3 r8_shots.py TILE BUILD_DIR OUT_DIR [job …]  (jobs listed in JOBS)."""
import sys, os, shutil, time
sys.path.insert(0, sys.argv[2])
import serve_tile
from playwright.sync_api import sync_playwright

TILE, BUILD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W = os.environ.get('R8_WORK', '.')   # the folder holding o8/, ow/ (the packs) and the sm-*.cw worlds
LABEL = b'TBLOCKS1'
JOBS = [  # name, pack zip, world, extra first-visit options
    ('winter-start', f'{W}/ow/default.zip', f'{W}/sm-start.cw'),
    ('storybook-start', f'{W}/o8/default.zip', f'{W}/sm-start.cw'),
    ('winter-gates', f'{W}/ow/default.zip', f'{W}/sm-gates.cw'),
    ('storybook-gates', f'{W}/o8/default.zip', f'{W}/sm-gates.cw'),
    ('winter-gates-close', f'{W}/ow/default.zip', f'{W}/sm-gates-close.cw'),
    ('storybook-gates-close', f'{W}/o8/default.zip', f'{W}/sm-gates-close.cw'),
    ('winter-gates-side', f'{W}/ow/default.zip', f'{W}/sm-gates-side.cw'),
    ('storybook-gates-side', f'{W}/o8/default.zip', f'{W}/sm-gates-side.cw'),
    ('winter-gate-thin', f'{W}/ow/default.zip', f'{W}/sm-gate-thin.cw'),
    ('storybook-gate-thin', f'{W}/o8/default.zip', f'{W}/sm-gate-thin.cw'),
    ('winter-gate-half', f'{W}/ow/default.zip', f'{W}/sm-gate-half.cw'),
    ('storybook-gate-half', f'{W}/o8/default.zip', f'{W}/sm-gate-half.cw'),
    ('winter-gate-full', f'{W}/ow/default.zip', f'{W}/sm-gate-full.cw'),
    ('storybook-gate-full', f'{W}/o8/default.zip', f'{W}/sm-gate-full.cw'),
    ('winter-room', f'{W}/ow/default.zip', f'{W}/sm-room.cw'),
    ('storybook-room', f'{W}/o8/default.zip', f'{W}/sm-room.cw'),
]
only = sys.argv[4:] or None

def make_tile(name, pack, world):
    d = f'{W}/tiles/{name}'
    shutil.rmtree(d, ignore_errors=True); shutil.copytree(TILE, d)
    open(f'{d}/static/default.zip.bin', 'wb').write(LABEL + open(pack, 'rb').read())
    open(f'{d}/static/soria-moria.cw.bin', 'wb').write(LABEL + open(world, 'rb').read())
    js = open(f'{d}/tile-host.js').read()
    old = "var DEFAULT_OPTIONS = 'viewdist=400\\ngui-showfps=False\\n' +"
    assert old in js
    open(f'{d}/tile-host.js', 'w').write(js.replace(old, old[:-3] + "gfx-lightingmode=Fancy\\n' +"))
    return d

os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])
    for name, pack, world in JOBS:
        if only and name not in only: continue
        d = make_tile(name, pack, world)
        url, srv, log = serve_tile.start(d)
        pg = b.new_page(viewport={'width': 960, 'height': 540})
        pg.goto(url + '/')
        pg.wait_for_timeout(14000)
        pg.mouse.move(480, 270)
        pg.keyboard.press('F1')        # hide the interface (hotbar, crosshair, held block)
        pg.wait_for_timeout(1500)
        pg.screenshot(path=f'{OUT}/{name}.png')
        pg.close(); srv.shutdown()
        print('shot', name)
    b.close()
