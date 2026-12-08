"""Thunderbird Blocks under two real loader chains (servers from loaders/a/servers.mjs must be running):
  A  Robin's current loader: @dasl/tile-loader 5.1.0 + @dasl/tile-server 4.4.0 (dock, shuttle, worker)
  B  Raku's loading server: @dasl/tile-loader 2.0.0 (Raku's pin) + Raku's own public\\ files, framed as Raku frames tiles
For each: the tile runs and starts in Soria Moria; its "blocks" hello reaches the host; every frame's sandbox,
allow and policy on the way down; pointer lock and fullscreen after a click; whether looking around and walking
still work when either is refused (since L1: a plain mouse move doesn't turn the view, a right drag does); at 960x540
the save note, Download and loading a world from a file; and About's Open in Raku (L5): A refuses the new tab, so the
typed address shows; B lets it open (the tile names here are under tiles.localhost, so the tile can't tell it's in
Raku; on Raku's real names it says nothing, checked in check_blocks.py). Round 7: after the first click, a piece of
music plays through each loader (its labelled file fetched and decoded; the waits shortened) and all 59 sounds are ready;
with a host that keeps worlds (host-src.js's worlds=1), Save level hands the world, its size and a JPEG poster up
through each loader (stage 3).
Usage: python3 -I check_chains.py OUT_PREFIX [GIFT.cw]
"""
import sys, io, json
import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

OUTP = sys.argv[1]
GIFT = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/checks/testhost/gift.cw'   # a small flat world, made by check_blocks.py
CHAINS = {'a': 'http://load.tiles.localhost:5233', 'b': 'load.tiles.localhost:5231'}
RAKU_LINK = 'https://raku.lexicographer.space/#t=at%3A%2F%2Fdid%3Aplc%3A6vxjigxrqizmbo56gojxico3%2Fing.dasl.masl%2F3n3zem5m6qktq&a=0'
results = []
def ok(label, cond, extra=''):
    results.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + label + (f'  ({extra})' if extra else ''), flush=True)
def note(label, extra=''): print('NOTE ' + label + (f'  ({extra})' if extra else ''), flush=True)

def gold(im, box):
    a = np.asarray(im.convert('RGB'), int)[box[1]:box[3], box[0]:box[2]]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return int(((r > 170) & (g > 130) & (b < 110) & (r - b > 80)).sum())

shots = {}
report = {}
ARGS = ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    for chain, load in CHAINS.items():
        for W, H in [(960, 540), (600, 720)]:
            tag = f'{chain.upper()} {W}x{H}'
            ctx = b.new_context(viewport={'width': W, 'height': H}, accept_downloads=True)
            pg = ctx.new_page(); logs = []; docs = {}
            pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}'))
            pg.on('pageerror', lambda e: logs.append(f'pageerror: {e}'))
            def on_resp(r):
                if r.request.resource_type == 'document':
                    docs[r.url.split('?')[0]] = r.headers.get('content-security-policy', '')
            pg.on('response', on_resp)
            choosers = []
            pg.on('filechooser', lambda fc: choosers.append(fc))   # listening from the start: enabling it late misses the game's chooser
            pg.goto(f'http://127.0.0.1:5240/{chain}.html?chain={chain}&load={load}&w={W}&h={H}')
            pg.wait_for_timeout(14000)
            err = pg.evaluate('window.__err || null')
            ok(f'{tag}: the host loaded the tile', err is None and pg.evaluate('!!window.__ready'), err or '')
            im = Image.open(io.BytesIO(pg.screenshot())).convert('RGB'); shots[f'{tag} start'] = im
            g = gold(im, (0, 0, W, int(H * 0.6)))
            ok(f'{tag}: the game runs and starts in Soria Moria', g > 15, f'{g} gold pixels')
            hl = pg.evaluate('hostLog')
            ok(f'{tag}: its "blocks" hello reaches the host through the loader',
               any(e['action'] == 'tiles-protocol-up-blocks-payload' and e['kind'] == 'hello' for e in hl), str(hl[:3]))
            # every frame on the way down, from the host page to the tile
            chain_info = []
            tileframe = None
            for fr in pg.frames[1:]:
                el = fr.frame_element()
                attrs = el.evaluate("e => ({sandbox: e.getAttribute('sandbox'), allow: e.getAttribute('allow'), csp: e.getAttribute('csp')})")
                host = fr.url.split('/')[2] if '://' in fr.url else fr.url
                csp = docs.get(fr.url.split('?')[0], '')
                sb = [d.strip() for d in csp.split(';') if d.strip().startswith('sandbox')]
                chain_info.append({'frame': host + '/' + '/'.join(fr.url.split('/')[3:])[:60], 'sandbox attr': attrs['sandbox'],
                                   'allow attr': attrs['allow'], 'policy sandbox': sb[0] if sb else None})
                try:
                    if fr.evaluate("!!document.getElementById('canvas')"): tileframe = fr
                except Exception: pass
            report[tag] = {'frames': chain_info}
            for c in chain_info: note(f'{tag} frame', json.dumps(c))
            ok(f'{tag}: found the tile\'s own frame', tileframe is not None)
            if tileframe is None:
                ctx.close(); continue
            fs = tileframe.evaluate("({enabled: document.fullscreenEnabled, policy: document.featurePolicy ? document.featurePolicy.allowsFeature('fullscreen') : null})")
            # click into the game: ClassiCube asks for pointer lock on a click
            pg.mouse.click(W / 2, H / 2); pg.wait_for_timeout(800)
            locked = tileframe.evaluate("!!document.pointerLockElement")
            focus = tileframe.evaluate('document.hasFocus()')
            ok(f'{tag}: a click puts the keyboard in the game', focus)
            plog = [l for l in logs if 'pointer lock' in l.lower() or 'pointerlock' in l.lower()]
            fsr = tileframe.evaluate("document.documentElement.requestFullscreen().then(() => 'granted', e => e.name + ': ' + e.message)")
            pg.wait_for_timeout(500)
            if fsr == 'granted': tileframe.evaluate("document.exitFullscreen().catch(() => {})")
            report[tag].update({'pointer lock': locked, 'pointer lock message': plog[:1], 'fullscreen': fs, 'fullscreen request': fsr})
            note(f'{tag}: pointer lock after a click', f'{"GRANTED" if locked else "REFUSED"}; {plog[:1]}')
            note(f'{tag}: fullscreen', f'enabled={fs["enabled"]}, policy={fs["policy"]}, request -> {fsr}')
            # with pointer lock refused (L1): plain moves don't turn the view; a drag with the right button does
            def snap(): return np.asarray(Image.open(io.BytesIO(pg.screenshot())).convert('L'), float)
            a0 = snap()
            pg.mouse.move(W / 2 + 150, H / 2, steps=10); pg.wait_for_timeout(600)
            a1 = snap(); move_d = np.abs(a1 - a0).mean()
            pg.mouse.move(W / 2, H / 2); pg.mouse.down(button='right'); pg.mouse.move(W / 2 - 200, H / 2, steps=12)
            pg.mouse.up(button='right'); pg.wait_for_timeout(600)
            a2 = snap(); drag_d = np.abs(a2 - a1).mean()
            shots[f'{tag} after mouse'] = Image.fromarray(a2.astype(np.uint8)).convert('RGB')
            if locked:
                note(f'{tag}: pointer lock granted, so the drag-to-look checks don\'t apply')
            else:
                ok(f'{tag}: pointer lock refused: moving the mouse (no button) doesn\'t turn the view', move_d < 1, f'mean change {move_d:.1f}')
                ok(f'{tag}: pointer lock refused: dragging with the right button turns the view', drag_d > 2, f'mean change {drag_d:.1f}')
            # walking: W for a second
            pg.keyboard.down('w'); pg.wait_for_timeout(1200); pg.keyboard.up('w'); pg.wait_for_timeout(400)
            a3 = snap(); walk_d = np.abs(a3 - a2).mean()
            ok(f'{tag}: the keyboard reaches the game (W walks forward)', walk_d > 2, f'mean change {walk_d:.1f}')
            pg.keyboard.down('ArrowRight'); pg.wait_for_timeout(1000); pg.keyboard.up('ArrowRight'); pg.wait_for_timeout(300)
            a4 = snap(); arrow_d = np.abs(a4 - a3).mean()
            ok(f'{tag}: the arrow keys turn the view (no pointer lock needed)', arrow_d > 2, f'mean change {arrow_d:.1f}')
            report[tag]['arrow change'] = round(arrow_d, 1)
            # round 7: music and sounds through the loader (the click above was the first); the waits shortened
            tileframe.evaluate('Module._Tile_MusicTestTimes(1, 2, 3, 4)')
            mp, ms = None, None
            for _ in range(48):
                ms = tileframe.evaluate('Module.tileMusic.state()')
                if ms['piece'] and ms['piece']['state'] == 'playing': mp = ms['piece']; break
                pg.wait_for_timeout(250)
            ok(f'{tag}: music plays through the loader (its labelled file fetched and decoded)', mp is not None, str(ms)[:200])
            nb = tileframe.evaluate('window.AUDIO ? Object.keys(AUDIO.buffers).length : 0')
            ok(f'{tag}: all 59 of the tile\'s sounds ready through the loader', nb == 59, str(nb))
            report[tag].update({'mouse move change': round(move_d, 1), 'drag change': round(drag_d, 1), 'walk change': round(walk_d, 1)})
            if W == 960:
                # loading a world from a file (Load level > Upload), then the save note and Download
                pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
                pg.mouse.click(640, 270); pg.wait_for_timeout(1200)                    # Load level...
                try:
                    pg.mouse.move(480, 450); pg.mouse.down(); pg.wait_for_timeout(100); pg.mouse.up()   # Upload
                    for _ in range(30):
                        if choosers: break
                        pg.wait_for_timeout(200)
                    if not choosers: raise RuntimeError('no file chooser')
                    choosers[0].set_files(GIFT); pg.wait_for_timeout(5000)
                    im = Image.open(io.BytesIO(pg.screenshot())).convert('RGB'); shots[f'{tag} loaded from a file'] = im
                    ok(f'{tag}: a world loaded from a file replaces Soria Moria', gold(im, (0, 0, W, int(H * 0.6))) < 5)
                except Exception as e:
                    ok(f'{tag}: a world loaded from a file replaces Soria Moria', False, str(e)[:160])
                pg.mouse.click(480, 495); pg.wait_for_timeout(900)                     # Done, back to the pause menu
                pg.mouse.click(640, 320); pg.wait_for_timeout(900)                     # Save level...
                shots[f'{tag} save screen'] = Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
                got = None
                try:
                    with pg.expect_download(timeout=6000) as dl:
                        pg.mouse.click(480, 450)                                       # Download
                    d = dl.value; data = open(d.path(), 'rb').read(); got = (d.suggested_filename, len(data), data[:2] == b'\x1f\x8b')
                except Exception as e:
                    got = None
                dmsg = [l for l in logs if 'download' in l.lower()]
                report[tag]['download'] = str(got) if got else ('refused: ' + (dmsg[-1][:160] if dmsg else 'no download event'))
                note(f'{tag}: Download on the save screen', report[tag]['download'])
            # the loading server's own header has a directive Chromium doesn't know (form-src): its message, not the tile's
            NOT_OURS = ("directive 'form-src'", "directive 'webrtc'", 'Blocked pointer lock', 'fullscreen is not allowed')   # the loaders' own policy words; the refusal noted above
            errs = [l for l in logs if l.startswith(('error', 'pageerror')) and 'favicon' not in l and not any(s in l for s in NOT_OURS)]
            ok(f'{tag}: no errors', not errs, '; '.join(errs[:2])[:300])
            ctx.close()

    # ---- Round 7, stage 3: a saved world's size and poster reach a host through each loader, 960 x 540 ----
    for chain, load in CHAINS.items():
        tag = f'{chain.upper()} worlds'
        ctx = b.new_context(viewport={'width': 960, 'height': 540})
        pg = ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}'))
        pg.goto(f'http://127.0.0.1:5240/{chain}.html?chain={chain}&load={load}&w=960&h=540&worlds=1'); pg.wait_for_timeout(14000)
        pg.mouse.click(480, 270); pg.wait_for_timeout(800)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
        pg.mouse.click(640, 320); pg.wait_for_timeout(1000)                           # Save level...
        for _ in range(20): pg.keyboard.press('Backspace')
        pg.keyboard.type('chainworld'); pg.wait_for_timeout(300)
        pg.mouse.click(480, 290); pg.wait_for_timeout(3500)                           # Save
        shots[f'{tag} after saving'] = Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
        m = pg.evaluate('savedMeta["chainworld.cw"] || null')
        ok(f'{tag}: world-saved reaches the host through the loader, a gzip .cw', bool(m) and m['head'][:2] == [0x1f, 0x8b], str(m)[:200])
        ok(f'{tag}: with the world\'s size (320 x 96 x 320)', bool(m) and m['size'] == {'x': 320, 'y': 96, 'z': 320}, str(m and m['size']))
        pst = m and m['poster']
        ok(f'{tag}: with a JPEG poster the box\'s shape (960 x 540), under 900 KB',
           bool(pst) and pst['type'] == 'image/jpeg' and pst['head'][:3] == [0xff, 0xd8, 0xff] and (pst['width'], pst['height']) == (960, 540)
           and 0 < pst['len'] <= 900000, str(pst))
        report[tag] = m
        ctx.close()

    # ---- About: Open in Raku (L5), 960 x 540 ----
    def energy(a, y0, y1): return float(np.abs(np.diff(a[y0:y1, 200:760], axis=1)).mean())
    for chain, load in CHAINS.items():
        tag = f'{chain.upper()} About'
        ctx = b.new_context(viewport={'width': 960, 'height': 540})
        ctx.add_init_script("(() => { const o = window.open; window.open = function (u, ...r) { window.__opened = String(u); return o.call(this, u, ...r); }; })()")
        requested = []
        ctx.route('https://raku.lexicographer.space/**', lambda r: (requested.append(r.request.url), r.abort()))
        pg = ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}'))
        pg.goto(f'http://127.0.0.1:5240/{chain}.html?chain={chain}&load={load}&w=960&h=540'); pg.wait_for_timeout(14000)
        tileframe = next((fr for fr in pg.frames[1:] if fr.evaluate("!!document.getElementById('canvas')")), None)
        pg.mouse.click(480, 270); pg.wait_for_timeout(800)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
        pg.mouse.click(960 - 65, 540 - 25); pg.wait_for_timeout(1000)                 # About
        a = np.asarray(Image.open(io.BytesIO(pg.screenshot())).convert('L'), float)
        ok(f'{tag}: offers Raku (one line and Open in Raku)', energy(a, 321, 340) > 15 and energy(a, 340, 378) < 10,
           f'{energy(a, 321, 340):.1f} / {energy(a, 340, 378):.1f}')
        pg.mouse.click(480 - 102, 540 - 45); pg.wait_for_timeout(1500)                 # Open in Raku
        im = Image.open(io.BytesIO(pg.screenshot())).convert('RGB'); shots[f'{tag} after Open'] = im
        a = np.asarray(im.convert('L'), float)
        asked = tileframe.evaluate('window.__opened || null') if tileframe else None
        ok(f'{tag}: the button asks for the tile\'s Raku link', asked == RAKU_LINK, str(asked))
        newtab = len(ctx.pages) > 1
        if chain == 'a':
            ok(f'{tag}: Robin\'s loader refuses the new tab, so the typed address shows',
               not newtab and energy(a, 321, 340) > 15 and energy(a, 340, 378) > 15, f'new tab {newtab}; {energy(a, 340, 378):.1f}')
        else:
            ok(f'{tag}: Raku\'s loading server lets the new tab open', newtab and len(requested) == 1, f'{len(ctx.pages) - 1} new tab')
        report[tag] = {'asked': asked, 'new tab': newtab}
        ctx.close()
    b.close()
json.dump(report, open(OUTP + '-report.json', 'w'), indent=2)
names = list(shots); tw = 320; rows = []
for n in names:
    im = shots[n]; t = im.resize((tw, int(tw * im.height / im.width))); ImageDraw.Draw(t).text((5, 5), n, fill=(255, 255, 0)); rows.append(t)
cols = 4; Hm = max(r.height for r in rows)
S = Image.new('RGB', (tw * cols + 18, (Hm + 6) * ((len(rows) + cols - 1) // cols)), (40, 40, 40))
for i, t in enumerate(rows): S.paste(t, ((i % cols) * (tw + 6), (i // cols) * (Hm + 6)))
S.save(OUTP + '-sheet.png')
print(f'{sum(results)} of {len(results)} passed')
