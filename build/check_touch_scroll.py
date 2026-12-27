"""A tile in a scrolling page, on a phone: swiping on the game must not scroll the page (finding from the gateways post,
Dec 9: ClassiCube's touch listeners are on the window, so phone browsers treat them as passive and ignore its
preventDefault; the page's own CSS has to say so: touch-action: none on html, body and the canvas, overscroll-behavior:
none on html and body). Fixed in build/page/index.html and build/page-mandala/index.html (Mandala Blocks stage 4).

A phone-sized Chromium (390 x 844, touch, mobile) opens a tall page with the tile framed halfway down, scrolls so the
frame is in view, waits for the game, then swipes on the game with real touches (CDP Input.dispatchTouchEvent: up,
down, sideways, and a two-finger pinch). Checked: the page scrolls when the swipe starts outside the frame (so the
check can see a scroll at all); swipes and a pinch on the game neither scroll nor zoom the page; the page's CSS says what it should.

Mandala Blocks only (building together's round, stage 2, MT7): **the tap after a pinch.** On the Android (Mandala Blocks
stage 5) a single tap after a pinch snapped the view from above straight down. The cause found: when the tile loses
focus, ClassiCube forgets every touch without lifting it (Input_Clear), so the grab kept a finger that never lifted: the
view stayed held, and the next touch in that finger's place carried on from where the old finger was last seen. Here an
Android phone's browser (its user agent, so the game is in touch mode), touches made in the page (so which finger lifts
is exact), the view from above on the start: a pinch, both fingers up, a tap (the plain case); a pinch, the second finger
up, the tile losing focus, the first finger up, a tap (the case that snapped); the view let go after each. Version 2's
game fails the second (the view turned about 150 degrees and tilted to a limit, and stayed held).
Usage: python3 -I check_touch_scroll.py TILE_FOLDER [TILE_FOLDER ...]   (e.g. ../tiles/mandala; each checked in turn)
"""
import http.server, json, os, sys, threading, time
from functools import partial
from pathlib import Path
from playwright.sync_api import sync_playwright

TILES = [Path(t).resolve() for t in sys.argv[1:]]
results = []
def ok(label, cond, extra=''):
    results.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + label + (f'  ({extra})' if extra else ''), flush=True)

PAGE = """<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<style>body { margin: 0; font: 16px system-ui; } .text { height: 1400px; padding: 16px; background: linear-gradient(#eee, #ccc); }
iframe { display: block; width: 100%; height: 220px; border: 0; }</style></head><body>
<div class="text">A blog post's words above the tile.</div>
<iframe id="t" src="/tile/index.html" allow="fullscreen; autoplay"></iframe>
<div class="text">More words below.</div></body></html>"""

class Handler(http.server.SimpleHTTPRequestHandler):
    tile = None
    def log_message(self, *a): pass
    def translate_path(self, path):
        p = path.split('?')[0]
        if p.startswith('/tile/'): return str(Handler.tile / p[6:])
        return super().translate_path(path)
    def do_GET(self):
        if self.path.split('?')[0] in ('/', '/post.html'):
            b = PAGE.encode(); self.send_response(200); self.send_header('content-type', 'text/html'); self.send_header('content-length', str(len(b)))
            self.end_headers(); self.wfile.write(b); return
        return super().do_GET()
    def guess_type(self, path):
        if str(path).endswith('.js'): return 'text/javascript'
        return super().guess_type(path)

srv = http.server.ThreadingHTTPServer(('127.0.0.1', 5251), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()

ANDROID = 'Mozilla/5.0 (Linux; Android 14; SM-S911B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36'
def pinch_then_tap(b, tag):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, is_mobile=True, has_touch=True, user_agent=ANDROID)
    pg = ctx.new_page(); pg.goto('http://127.0.0.1:5251/post.html')
    pg.evaluate("document.getElementById('t').scrollIntoView({ block: 'center' })")
    frame = next(f for f in pg.frames if f.url.endswith('/tile/index.html'))
    for _ in range(120):
        try:
            if frame.evaluate('!!(window.Module && Module.calledRun && Module.tileRoll && Module._Tile_TestRoll(1) === 1)'): break
        except Exception: pass
        pg.wait_for_timeout(500)
    pg.wait_for_timeout(2000)
    V = lambda: frame.evaluate('[7, 8, 10].map(function (i) { return Module._Tile_TestRoll(i); })')   # turn, tilt (x100), held
    frame.evaluate("""0, window.__touch = function (kind, changed, down) {
      var c = document.getElementById('canvas');
      var T = function (p) { return new Touch({ identifier: p[0], target: c, clientX: p[1], clientY: p[2], pageX: p[1], pageY: p[2], screenX: p[1], screenY: p[2] }); };
      c.dispatchEvent(new TouchEvent(kind, { bubbles: true, cancelable: true, changedTouches: changed.map(T), touches: down.map(T), targetTouches: down.map(T) }));
    }, 0""")
    def touch(kind, changed, down):
        frame.evaluate('([k, c, d]) => __touch(k, c, d)', [kind, changed, down]); pg.wait_for_timeout(60)
    ids = [10]
    def pinch(lift):   # two fingers on empty space in the middle of the box, apart; then lifted as `lift` says
        ids[0] += 2; a, c = ids[0], ids[0] + 1
        touch('touchstart', [[a, 160, 110]], [[a, 160, 110]])
        touch('touchstart', [[c, 230, 110]], [[a, 160, 110], [c, 230, 110]])
        f0, f1 = [a, 160, 110], [c, 230, 110]
        for i in range(6):
            f0, f1 = [a, 160 - 8 * (i + 1), 110 + i], [c, 230 + 8 * (i + 1), 110 - i]
            touch('touchmove', [f0, f1], [f0, f1])
        if lift == 'both': touch('touchend', [f0, f1], [])
        else:   # the second finger up, the tile losing focus (ClassiCube forgets its touches), the first finger up
            touch('touchend', [f1], [f0])
            frame.evaluate("window.dispatchEvent(new FocusEvent('blur'))"); pg.wait_for_timeout(100)
            touch('touchend', [f0], [])
        pg.wait_for_timeout(400)
    def tap():   # one finger, high on the left, away from the start's buttons (lower down)
        ids[0] += 1
        touch('touchstart', [[ids[0], 60, 40]], [[ids[0], 60, 40]]); touch('touchend', [[ids[0], 60, 40]], [])
        pg.wait_for_timeout(600)
    for lift, what in (('both', 'a pinch, both fingers up'), ('blur', 'a pinch, one finger up, the tile losing focus, the other up')):
        pinch(lift); v0 = V()
        ok(f'{tag}: {what}: the view let go', v0[2] == 0, v0)
        tap(); v1 = V()
        turned = abs(((v1[0] - v0[0]) / 100 + 180) % 360 - 180)
        ok(f'{tag}: {what}, then a tap: the view neither turns nor tilts (MT7)', turned < 2 and abs(v1[1] - v0[1]) < 200 and v1[2] == 0, (v0, v1))
    ok(f'{tag}: still on the start (the taps were on empty space)', frame.evaluate('Module._Tile_TestRoll(1)') == 1)
    ctx.close()

ARGS = ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    for tile in TILES:
        Handler.tile = tile
        tag = tile.name
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=3, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.goto('http://127.0.0.1:5251/post.html')
        pg.evaluate("document.getElementById('t').scrollIntoView({ block: 'center' })")
        fr = pg.frame_locator('#t')
        frame = next(f for f in pg.frames if f.url.endswith('/tile/index.html'))
        started = False
        for _ in range(120):
            try:
                if frame.evaluate('!!(window.Module && Module.canvas && Module.canvas.width > 0 && Module.calledRun)'): started = True; break
            except Exception: pass
            pg.wait_for_timeout(500)
        ok(f'{tag}: the game runs in a frame in a scrolling page, phone-sized', started)
        pg.wait_for_timeout(3000)
        cdp = ctx.new_cdp_session(pg)
        box = pg.locator('#t').bounding_box()
        cx, cy = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
        def swipe(points_from, points_to, steps=12):
            n = len(points_from)
            tp = lambda pts: [{'x': x, 'y': y, 'id': i, 'radiusX': 4, 'radiusY': 4, 'force': 1} for i, (x, y) in enumerate(pts)]
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': tp(points_from)})
            for s in range(1, steps + 1):
                cur = [(a[0] + (c[0] - a[0]) * s / steps, a[1] + (c[1] - a[1]) * s / steps) for a, c in zip(points_from, points_to)]
                cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': tp(cur)})
                time.sleep(0.016)
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
            pg.wait_for_timeout(700)
        sy = lambda: pg.evaluate('Math.round(window.scrollY)')
        # first, a swipe above the frame, on the page's own words: it does scroll (so the check can see a scroll at all)
        tx = box['x'] + box['width'] / 2; ty = max(box['y'] - 120, 140)
        yc = sy()
        swipe([(tx, ty + 60)], [(tx, ty - 60)])
        ok(f'{tag}: a swipe on the page\'s own words scrolls it', sy() != yc, f'{yc} -> {sy()}')
        pg.evaluate("document.getElementById('t').scrollIntoView({ block: 'center' })"); pg.wait_for_timeout(500)
        box = pg.locator('#t').bounding_box()
        cx, cy = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
        y0 = sy()
        swipe([(cx, cy + 60)], [(cx, cy - 60)])
        y1 = sy()
        ok(f'{tag}: a swipe up on the game doesn\'t scroll the page', y1 == y0, f'{y0} -> {y1}')
        swipe([(cx, cy - 60)], [(cx, cy + 60)])
        y2 = sy()
        ok(f'{tag}: a swipe down on the game doesn\'t scroll the page', y2 == y1, f'{y1} -> {y2}')
        # which way the game is looking: Mandala Blocks' view from above (its turn), or the player's yaw
        look = lambda: frame.evaluate("Module.tileRoll && Module._Tile_TestRoll(0) ? Module._Tile_TestRoll(7) : Math.round(Module._Tile_TestPlayer(3) * 100)")
        l0 = look()
        swipe([(cx - 80, cy)], [(cx + 80, cy + 30)])
        y3 = sy()
        ok(f'{tag}: a sideways swipe on the game doesn\'t scroll the page', y3 == y2, f'{y2} -> {y3}')
        ok(f'{tag}: ...and the game still gets it: the view turns', look() != l0, f'{l0} -> {look()}')
        swipe([(cx - 30, cy), (cx + 30, cy)], [(cx - 90, cy - 40), (cx + 90, cy + 40)])
        y4 = sy()
        zoom = pg.evaluate('window.visualViewport ? window.visualViewport.scale : 1')
        ok(f'{tag}: a two-finger pinch on the game neither scrolls nor zooms the page', y4 == y3 and abs(zoom - 1) < 0.01, f'{y3} -> {y4}, zoom {zoom}')
        css = frame.evaluate("""() => { const s = (e) => getComputedStyle(e);
          return { html: [s(document.documentElement).touchAction, s(document.documentElement).overscrollBehaviorY],
                   body: [s(document.body).touchAction, s(document.body).overscrollBehaviorY], canvas: s(document.getElementById('canvas')).touchAction }; }""")
        ok(f'{tag}: the page says touch-action none (html, body, canvas) and overscroll-behavior none (html, body)',
           css['html'] == ['none', 'none'] and css['body'] == ['none', 'none'] and css['canvas'] == 'none', json.dumps(css))
        ctx.close()
        if (tile / 'mandala-gen.js').exists() or (tile / 'dango-gen.js').exists(): pinch_then_tap(b, tag)
    b.close()
srv.shutdown()
print(f'\n{sum(results)} of {len(results)} checks pass')
sys.exit(0 if all(results) else 1)
