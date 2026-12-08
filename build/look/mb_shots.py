"""Mandala Blocks, stage 2 (the Mandala pack): pictures of rolled worlds in the real game, in a chosen pack.
Usage: python3 -I mb_shots.py TILE_DIR BUILD_DIR MANDALA_DIR WORK_DIR OUT_DIR PACK_ZIP name=family,points,palette,seed[,height,pitch,dist[,x,z,yaw,pitch]] ...
Each job copies the tile (version 7) with the world (MANDALA_DIR/view_world.mjs; height "spawn" keeps the world's own
spawn) in place of Soria Moria and PACK_ZIP in place of the Storybook pack (the pack every first visit starts in),
opens it, hides the interface (F1) and takes a picture at 960 x 540 (Fancy lighting, the tile's first-visit default)."""
import sys, os, shutil, subprocess
sys.path.insert(0, sys.argv[2])
import serve_tile
from playwright.sync_api import sync_playwright

TILE, BUILD, MANDALA, WORK, OUT, PACK = sys.argv[1:7]
JOBS = [a.split('=', 1) for a in sys.argv[7:]]
LABEL = b'TBLOCKS1'
HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader'])
    for name, spec in JOBS:
        parts = spec.split(',')
        d = os.path.join(WORK, 'tile-' + name)
        shutil.rmtree(d, ignore_errors=True); shutil.copytree(TILE, d)
        cw = os.path.join(WORK, name + '.cw')
        subprocess.run(['node', os.path.join(HERE, 'mb_view_world.mjs'), MANDALA, cw] + parts, check=True)
        open(os.path.join(d, 'static', 'soria-moria.cw.bin'), 'wb').write(LABEL + open(cw, 'rb').read())
        open(os.path.join(d, 'static', 'packs', 'storybook.zip.bin'), 'wb').write(LABEL + open(PACK, 'rb').read())
        url, srv, log = serve_tile.start(d)
        pg = b.new_page(viewport={'width': 960, 'height': 540})
        pg.goto(url + '/')
        pg.wait_for_timeout(int(os.environ.get('SHOT_WAIT', '16000')))
        pg.mouse.move(480, 270)
        pg.keyboard.press('F1')
        pg.wait_for_timeout(2500)
        pg.screenshot(path=os.path.join(OUT, name + '.png'))
        pg.close(); srv.shutdown(); shutil.rmtree(d, ignore_errors=True)
        print('shot', name, flush=True)
    b.close()
