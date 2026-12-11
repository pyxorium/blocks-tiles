"""The long press on iOS (himmel, Dec 11, on Mandala Blocks version 2 in his host and the mu iOS app): tap and hold
brought up iOS's copy/paste bubble and selected the whole tile. A long press on iOS is its text-selection gesture, not
`contextmenu` (which tile-host.js already stops on the canvas), so the page's own CSS has to say nothing on it can be
selected or called out: user-select none and -webkit-touch-callout none on html, body and the canvas, with text boxes
(the game's phone keyboard is an <input> or <textarea> it adds to the page) left selectable so typing still works.

iOS itself can't be run here. Checked in Chromium, phone-sized with touch and in a desktop window, on the tile's page:
the page's CSS says what it should (computed, and the callout rule in the page's own style text, since Chromium drops a
property it doesn't know); an <input> added as the game adds its keyboard box is still selectable (computed user-select
text) and takes text. (Selecting everything, or a mouse drag, selects nothing on version 2's page in Chromium either:
the tile has no text to select there, so those prove nothing and aren't checked; iOS selects the elements themselves.)
Proved to fail on version 2's page (the same tile folder with the old index.html).
Usage: python3 -I check_long_press.py TILE_FOLDER [TILE_FOLDER ...]   (e.g. ../tiles/mandala)
"""
import http.server, sys, threading
from functools import partial
from pathlib import Path
from playwright.sync_api import sync_playwright

TILES = [Path(t).resolve() for t in sys.argv[1:]]
results = []
def ok(label, cond, extra=''):
    results.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + label + (f'  ({extra})' if extra else ''), flush=True)

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

PROBE = """() => {
  const cs = (el) => { const s = getComputedStyle(el); return [s.userSelect, s.webkitUserSelect]; };
  const rules = [...document.querySelectorAll('style')].map(e => e.textContent).join('\\n');
  return { html: cs(document.documentElement), body: cs(document.body), canvas: cs(document.getElementById('canvas')),
           callout: /touch-callout:\\s*none/.test(rules) };
}"""
_UNUSED = """() => { getSelection().removeAllRanges(); document.execCommand('selectAll');
  const s = getSelection(); return { collapsed: s.isCollapsed, text: s.toString() }; }"""
INPUT = """() => { const i = document.createElement('input'); i.type = 'text'; i.id = 'probe';
  i.style.cssText = 'position:fixed;left:10px;top:10px;width:200px;z-index:9'; document.body.appendChild(i);
  const s = getComputedStyle(i); return [s.userSelect, s.webkitUserSelect]; }"""

with sync_playwright() as pw:
    browser = pw.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader'])
    for tile in TILES:
        name = tile.name
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(tile)))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{srv.server_address[1]}/index.html'
        for kind, opts in (('phone', dict(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True,
                                          user_agent='Mozilla/5.0 (Linux; Android 14; SM-S911B) AppleWebKit/537.36 '
                                                     '(KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36')),
                           ('desktop', dict(viewport={'width': 960, 'height': 540}))):
            ctx = browser.new_context(**opts); page = ctx.new_page()
            page.goto(url); page.wait_for_timeout(1500)
            p = page.evaluate(PROBE)
            ok(f'{name}, {kind}: html, body and the canvas say user-select none',
               all(v == ['none', 'none'] for v in (p['html'], p['body'], p['canvas'])), p)
            ok(f'{name}, {kind}: the stylesheet says -webkit-touch-callout none', p['callout'])
            i = page.evaluate(INPUT)
            ok(f'{name}, {kind}: a text box (as the game adds for the phone keyboard) stays selectable', i == ['text', 'text'], i)
            page.fill('#probe', 'hello builders')   # (the game takes key presses on the window; its own box handles them)
            v = page.evaluate("() => document.getElementById('probe').value")
            page.evaluate("() => { const i = document.getElementById('probe'); i.select(); }")
            sel = page.evaluate("() => { const i = document.getElementById('probe'); return i.selectionEnd - i.selectionStart; }")
            ok(f'{name}, {kind}: ...and takes text, and its text can be selected', v == 'hello builders' and sel == len(v), (v, sel))
            ctx.close()
        srv.shutdown()
    browser.close()
print(f'\n{sum(results)} of {len(results)} checks pass')
sys.exit(0 if all(results) else 1)
