"""Dango Blocks: the same recipe gives the same bytes in a browser as in Node (run in a Claude chat's sandbox).
Usage: python3 check_browser.py   (rolls every recipe in test/recipes.mjs in Chromium and compares with test/expected-v1.json)"""
import functools, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright
D = os.path.dirname(os.path.abspath(__file__)); want = json.load(open(os.path.join(D, 'test', 'expected-v1.json')))
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def guess_type(self, p): return 'text/javascript' if p.endswith(('.js', '.mjs')) else 'text/html'
    def do_GET(self):
        if self.path != '/': return super().do_GET()
        self.send_response(200); self.send_header('Content-Type', 'text/html'); self.end_headers(); self.wfile.write(b'<!doctype html><title>check</title>')
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=D)); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); pg.goto(f'http://127.0.0.1:{srv.server_address[1]}/')
    got = pg.evaluate("""async () => { const M = await import('/dango.js'), { RECIPES } = await import('/test/recipes.mjs'), out = {}, t = performance.now();
      for (const [k, r] of Object.entries(RECIPES)) out[k] = [...new Uint8Array(await crypto.subtle.digest('SHA-256', M.roll(r.recipe, r.house).cw))].map((x) => x.toString(16).padStart(2, '0')).join('');
      return [out, Math.round((performance.now() - t) / Object.keys(out).length)]; }"""); b.close()
bad = [k for k in want if got[0].get(k) != want[k]]
print('PASS' if not bad else 'FAIL ' + ' '.join(bad), f'Chromium gives the same bytes as Node for {len(want)} recipes, about {got[1]} ms a roll'); sys.exit(1 if bad else 0)
