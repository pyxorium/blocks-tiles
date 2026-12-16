"""Pack animations (stage 4, Dec 16 2026; claude/blocks-pack-animations-plan.md): the animated packs in the real game.

Usage: python3 -I check_pack_anims.py TILE_DIR TEST_HOST_HTML OUT_PREFIX [STILL_PACK.zip]
  STILL_PACK.zip: a pack without animation files, uploaded as a player's own (default: make_pack.py storybook
  --no-anims, built into OUT_PREFIX's folder).

A test world (a stone floor, a pool of still water on the left, a field of light blocks on the right, the player
looking a little down at both) is handed in by the test host (#gift). For each pack:
  - water pixels differ between two screenshots about a second apart, and so do the light block's (a third and a
    fourth shot a little later each, so a loop that comes round in exactly the gap can't hide the flame; a pixel counts
    as changed by more than 1 of 255 in any colour, since the lamp's glow breathes by only a few levels);
  - the plain stone floor doesn't change (the camera stands still: only the pictures move);
  - no red line about animations in the game's chat (the last ten lines).
Then, in "Change texture pack": Winter, Mandala and Storybook picked in turn by clicking them (pack-chosen each
time, the world handed in again so the camera is back at its spot), each moving; a player's own pack without
animation files, uploaded through Upload, stays still (pack-chosen { pack: null }); Storybook picked again moves
again. Self-test: a broken pack (a frame outside animations.png) uploaded the same way gives a red line, so the
"no red line" check can see one.
Proved to fail on a tile with today's still packs (version 9's): the water and the light block don't move.
"""
import sys, os, io, gzip, struct, threading, http.server, functools, subprocess, zipfile, time
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from serve_tile import start as serve_tile

TILE, HOSTHTML, OUTP = sys.argv[1:4]
results = []
def ok(label, cond, extra=''):
    results.append(bool(cond))
    print(('PASS ' if cond else 'FAIL ') + label + (f'  [{extra}]' if extra else ''), flush=True)

work = os.path.join(os.path.dirname(os.path.abspath(OUTP)), 'packanims'); os.makedirs(work, exist_ok=True)
if len(sys.argv) > 4:
    STILL = sys.argv[4]
else:
    subprocess.run([sys.executable, '-I', os.path.join(HERE, 'make_pack.py'), os.path.join(work, 'still'), 'storybook', '--no-anims'],
                   check=True, stdout=subprocess.DEVNULL)
    STILL = os.path.join(work, 'still', 'default.zip')
# a broken pack: the still pack plus animations.txt naming a frame outside animations.png (16 x 16)
BROKEN = os.path.join(work, 'Broken.zip')
with zipfile.ZipFile(STILL) as zi, zipfile.ZipFile(BROKEN, 'w', zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist(): zo.writestr(it, zi.read(it.filename))
    buf = io.BytesIO(); Image.new('RGBA', (16, 16), (255, 0, 0, 255)).save(buf, 'PNG')
    zo.writestr('animations.png', buf.getvalue())
    zo.writestr('animations.txt', '14 0 0 0 16 4 4\n')        # 4 frames from x 0: three of them outside the picture

# ---------- the test world ----------
def nm(n): e = n.encode(); return struct.pack('>H', len(e)) + e
def world():
    W, H, L = 64, 32, 64
    b = np.zeros((H, L, W), np.uint8); b[0] = 7; b[1:13] = 1          # stone up to y 12
    b[12, 8:40, 8:31] = 9                                             # still water, left
    for z in range(8, 40, 2):
        for x in range(34, 56, 2): b[13, z, x] = 66                   # the light block (added to every world as it loads)
    nbt = (b'\x0a' + nm('ClassicWorld') + b'\x01' + nm('FormatVersion') + b'\x01'
           + b'\x07' + nm('UUID') + struct.pack('>i', 16) + bytes(16)
           + b'\x02' + nm('X') + struct.pack('>h', W) + b'\x02' + nm('Y') + struct.pack('>h', H) + b'\x02' + nm('Z') + struct.pack('>h', L)
           + b'\x0a' + nm('Spawn') + b'\x02' + nm('X') + struct.pack('>h', 32) + b'\x02' + nm('Y') + struct.pack('>h', 20)
           + b'\x02' + nm('Z') + struct.pack('>h', 46) + b'\x01' + nm('H') + b'\x00' + b'\x01' + nm('P') + bytes([16]) + b'\x00'
           + b'\x07' + nm('BlockArray') + struct.pack('>i', b.size) + b.tobytes() + b'\x00')
    return gzip.compress(nbt)
# where they are on a 960 x 540 screen from the spawn (looked at once, the same in every pack)
BOX = {'water': (10, 140, 400, 205), 'light': (500, 115, 950, 200), 'stone': (60, 300, 560, 450)}

base, srv, _ = serve_tile(TILE)
hostdir = os.path.join(work, 'host'); os.makedirs(hostdir, exist_ok=True)
open(os.path.join(hostdir, 'index.html'), 'w').write(open(HOSTHTML).read())
open(os.path.join(hostdir, 'anim.cw'), 'wb').write(world())
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
hs = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=hostdir))
threading.Thread(target=hs.serve_forever, daemon=True).start()
# where "Change texture pack..." and the list's Upload are at 960 x 540 (Mandala Blocks' pause menu has its row of
# two under the six, so the six sit higher)
MANDALA = os.path.exists(os.path.join(TILE, 'mandala-gen.js'))
MENU = {'packs': (320, 245) if MANDALA else (320, 270), 'upload': 450}
FIRST = 'mandala' if MANDALA else 'storybook'
HBASE = f'http://localhost:{hs.server_address[1]}/index.html'

def arr(png): return np.asarray(Image.open(io.BytesIO(png)).convert('RGB'), int)
def changed(a, b, box):
    x0, y0, x1, y1 = box
    return float((np.abs(a[y0:y1, x0:x1] - b[y0:y1, x0:x1]).max(axis=2) > 1).mean())   # the lamp's glow breathes by a few levels

with sync_playwright() as p:
    br = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader'])
    pg = br.new_page(viewport={'width': 960, 'height': 540})
    pg.goto(f'{HBASE}?world=anim.cw&tile={base}/#gift'); pg.wait_for_timeout(14000)
    fr = pg.frames[1]
    def chat(n=10): return [fr.evaluate(f'UTF8ToString(_Tile_TestChatLine({i}))') for i in range(n)]
    def red(lines): return [l for l in lines if l.startswith('&c')]
    def moves(tag, expect=True):
        t0 = time.time(); a = arr(pg.screenshot(timeout=90000)); pg.wait_for_timeout(700)
        t1 = time.time(); b = arr(pg.screenshot(timeout=90000)); pg.wait_for_timeout(300)
        c = arr(pg.screenshot(timeout=90000)); pg.wait_for_timeout(300)
        d = arr(pg.screenshot(timeout=90000)); gap = t1 - t0
        w, s = changed(a, b, BOX['water']), changed(a, b, BOX['stone'])
        l1, l2 = changed(a, b, BOX['light']), max(changed(a, c, BOX['light']), changed(a, d, BOX['light']))
        Image.fromarray(a.astype(np.uint8)).save(f'{OUTP}packanims-{tag}.png')
        info = f'gap {gap:.2f} s; water {w:.3f}, light {l1:.3f}/{l2:.3f}, stone {s:.3f} of pixels changed'
        if expect:
            ok(f'{tag}: the water moves', w > 0.02, info)
            ok(f'{tag}: the light block moves', max(l1, l2) > 0.002, info)
        else:
            ok(f'{tag}: the water stays still', w == 0, info)
            ok(f'{tag}: the light block stays still', max(l1, l2) == 0, info)
        ok(f'{tag}: the stone floor stays still (only the pictures move)', s == 0, info)
    def no_red(tag):
        r = red(chat()); ok(f'{tag}: no red line in the chat', not r, '; '.join(r))
    def reset():   # hand the world in again: the camera back at its spot (menu clicks may have turned it)
        pg.evaluate('fetch("anim.cw").then(r => r.arrayBuffer()).then(b => sendWorld("anim.cw", b))'); pg.wait_for_timeout(9000)
    def open_list():
        pg.frame_locator('#t').locator('canvas').focus(); pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
        pg.mouse.click(*MENU['packs']); pg.wait_for_timeout(1200)           # Change texture pack...
    def chosen(): return [e for e in pg.evaluate('hostLog') if e.get('kind') == 'pack-chosen']
    def pick(row_y, name):
        n = len(chosen()); open_list(); pg.mouse.click(480, row_y); pg.wait_for_timeout(2500)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(1000); reset()
        c = chosen()[n:]
        return c[-1].get('pack', 'missing') if c else 'nothing'
    def upload(path, name):
        # Upload as the game does it: the button asks the browser for a file (interop_OpenFileDialog), whose change
        # handler writes the chosen file into texpacks/ and hands it to Window_OnFileUploaded. Headless Chromium shows
        # no picker for the frame's hidden input, so after clicking Upload the check does the handler's two steps itself,
        # with the game's own functions.
        n = len(chosen()); open_list()
        pg.mouse.click(480, MENU['upload']); pg.wait_for_timeout(800)        # Upload
        fr.evaluate("""(b) => { const p = 'texpacks/' + b.name; CCFS.writeFile(p, new Uint8Array(b.bytes));
                                _interop_callStringFunc('Window_OnFileUploaded', p); }""",
                    {'name': name, 'bytes': list(open(path, 'rb').read())})
        pg.wait_for_timeout(3000); pg.keyboard.press('Escape'); pg.wait_for_timeout(1000); reset()
        c = chosen()[n:]
        return c[-1].get('pack', 'missing') if c else 'nothing'

    packs = sorted(os.path.basename(x) for x in fr.evaluate("CCFS.readdir('texpacks')") if x not in ('.', '..'))
    ok('texpacks/ holds the three packs and the base', packs == ['Mandala.zip', 'Storybook.zip', 'Winter.zip', 'default.zip'], str(packs))
    moves(f'{FIRST} (first visit)'); no_red(f'{FIRST} (first visit)')
    for y, name in ((270, 'winter'), (170, 'mandala'), (220, 'storybook')):     # the list: Mandala, Storybook, Winter
        got = pick(y, name)
        ok(f'picking {name.title()} in Change texture pack: pack-chosen {{ pack: "{name}" }}', got == name, str(got))
        moves(name); no_red(name)
    got = upload(STILL, 'Mine.zip')
    ok("a player's own pack (no animation files) uploaded: pack-chosen { pack: null }", got is None, str(got))
    moves("a player's own still pack", expect=False); no_red("a player's own still pack")
    got = pick(270, 'storybook')     # with Mine.zip the list is Mandala, Mine, Storybook, Winter
    ok('Storybook picked again after it', got == 'storybook', str(got))
    moves('storybook again'); no_red('storybook again')
    # self-test: the red-line check can see a red line
    before = chat()
    upload(BROKEN, 'Broken.zip')
    r = [l for l in red(chat()) if 'nimation' in l]
    ok('self-test: a broken pack (a frame outside animations.png) gives a red line about animations', r, '; '.join(r[:2]) or str(chat()[:4]))
    br.close()

print(f'{sum(results)} of {len(results)} passed', flush=True)
sys.exit(0 if all(results) else 1)
