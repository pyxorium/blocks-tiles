"""Dango Blocks, stage 2: pictures of rolled worlds in the real game (run in a Claude chat's sandbox).
Usage: python3 shots.py TILE_DIR BUILD_DIR PACKS_DIR WORK_DIR OUT_DIR JOBS.json
TILE_DIR: Thunderbird Blocks' tile folder; PACKS_DIR: one make_pack.py output per colour (mint/default.zip …);
JOBS.json: {"name": {"seed": 4417, "land": "woods", "colour": "mint", "house": …, "view": …}, …} (view_world.mjs says what a job may hold;
"pack": another folder in PACKS_DIR, to compare packs).
Each job copies the tile with the world in place of Soria Moria and the colour's pack in place of Storybook's, opens it,
hides the interface (F1) and takes a picture at 960 x 540, in Fancy lighting (the tile's first-visit default)."""
import json, os, shutil, subprocess, sys
sys.path.insert(0, sys.argv[2])
import serve_tile
from playwright.sync_api import sync_playwright
TILE, BUILD, PACKS, WORK, OUT = sys.argv[1:6]
JOBS = json.load(open(sys.argv[6])); LABEL = b'TBLOCKS1'; HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True); os.makedirs(WORK, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader'])
    for name, job in JOBS.items():
        d = os.path.join(WORK, 'tile-' + name); shutil.rmtree(d, ignore_errors=True); shutil.copytree(TILE, d)
        cw = os.path.join(WORK, name + '.cw')
        subprocess.run(['node', os.path.join(HERE, 'view_world.mjs'), cw, json.dumps(job)], check=True, stdout=subprocess.DEVNULL)
        open(os.path.join(d, 'static', 'soria-moria.cw.bin'), 'wb').write(LABEL + open(cw, 'rb').read())
        open(os.path.join(d, 'static', 'packs', 'storybook.zip.bin'), 'wb').write(LABEL + open(os.path.join(PACKS, job.get('pack', job['colour']), 'default.zip'), 'rb').read())
        url, srv, log = serve_tile.start(d)
        pg = b.new_page(viewport={'width': 960, 'height': 540}); errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto(url + '/'); pg.wait_for_timeout(int(job.get('wait', os.environ.get('SHOT_WAIT', '12000'))))
        pg.mouse.move(480, 270); pg.keyboard.press('F1'); pg.wait_for_timeout(1500)
        pg.screenshot(path=os.path.join(OUT, name + '.png'))
        pg.close(); srv.shutdown(); shutil.rmtree(d, ignore_errors=True)
        print('shot', name, errors or '', flush=True)
    b.close()
