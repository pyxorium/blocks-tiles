"""Mandala Blocks, stage 1: pictures of rolled worlds in the real game, from the air (run in a Claude chat's sandbox).
Usage: python3 -I shots.py TILE_DIR BUILD_DIR WORK_DIR OUT_DIR name=family,points,palette,seed[,height,pitch,dist] ...
TILE_DIR: Thunderbird Blocks' tile folder (version 7); BUILD_DIR: its build folder (serve_tile.py). Each job copies the
tile with the world (view_world.mjs) in place of Soria Moria, opens it, hides the interface (F1) and takes a picture."""
import sys, os, shutil, subprocess
sys.path.insert(0, sys.argv[2])
import serve_tile
from playwright.sync_api import sync_playwright

TILE, BUILD, WORK, OUT = sys.argv[1:5]
JOBS = [a.split('=', 1) for a in sys.argv[5:]]
HERE = os.path.dirname(os.path.abspath(__file__))
LABEL = b'TBLOCKS1'
os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader'])
    for name, spec in JOBS:
        parts = spec.split(',')
        d = os.path.join(WORK, 'tile-' + name)
        shutil.rmtree(d, ignore_errors=True); shutil.copytree(TILE, d)
        cw = os.path.join(WORK, name + '.cw')
        subprocess.run(['node', os.path.join(HERE, 'view_world.mjs'), cw] + parts, check=True)
        open(os.path.join(d, 'static', 'soria-moria.cw.bin'), 'wb').write(LABEL + open(cw, 'rb').read())
        url, srv, log = serve_tile.start(d)
        pg = b.new_page(viewport={'width': 960, 'height': 540})
        pg.goto(url + '/')
        pg.wait_for_timeout(int(os.environ.get('SHOT_WAIT', '16000')))   # longer lets the game's physics run first
        pg.mouse.move(480, 270)
        pg.keyboard.press('F1')
        pg.wait_for_timeout(2500)
        pg.screenshot(path=os.path.join(OUT, name + '.png'))
        pg.close(); srv.shutdown()
        print('shot', name, flush=True)
    b.close()
