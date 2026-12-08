"""Mandala Blocks, stage 1: the same recipe gives the same bytes in a browser as in Node (run in a Claude chat's sandbox).
Usage: python3 -I check_browser.py MANDALA_DIR   (rolls every recipe in test/expected-v1.json in Chromium and compares)."""
import sys, os, json, threading, http.server, functools
from playwright.sync_api import sync_playwright
D = os.path.abspath(sys.argv[1])
expected = json.load(open(os.path.join(D, 'test', 'expected-v1.json')))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def guess_type(self, p): return 'text/javascript' if p.endswith(('.js', '.mjs')) else super().guess_type(p)
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=D))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{srv.server_address[1]}'
open(os.path.join(D, '_check.html'), 'w').write('<!doctype html><meta charset="utf-8"><script type="module">import * as M from "./mandala.js"; window.M = M;</script>')
bad = 0
try:
  with sync_playwright() as p:
      b = getattr(p, os.environ.get('ENGINE', 'chromium')).launch()
      pg = b.new_page(); pg.goto(base + '/_check.html'); pg.wait_for_function('window.M')
      for key, want in expected.items():
          fam, pts, pal, seed = key.split('-')
          got = pg.evaluate("""async ([f, p, pal, s]) => { const r = M.roll({ seed: s, choices: { family: f, points: p, palette: pal } });
              const h = await crypto.subtle.digest('SHA-256', r.cw); return Array.from(new Uint8Array(h)).map(x => x.toString(16).padStart(2, '0')).join(''); }""",
              [fam, int(pts), pal, int(seed)])
          if got != want: bad += 1; print('DIFF', key)
      b.close()
finally:
    os.remove(os.path.join(D, '_check.html'))
print(f'{"PASS" if not bad else "FAIL"} {os.environ.get("ENGINE", "chromium")} gives the same bytes as Node for {len(expected)} recipes')
sys.exit(1 if bad else 0)
