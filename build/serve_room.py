"""Thunderbird Blocks: the test room for building together (stage 1), served beside a copy of the tile.

Usage (directly in C:\\thunderbird-cafe\\thunderbird-blocks):  py build\\serve_room.py TILE_DIR [OVERLAY_DIR] [--port 8095]
                                                                [--worlds WORLDS_DIR]
  then open http://127.0.0.1:8095/test-room.html?copies=2  (add &delay=100 for a slower network)
  TILE_DIR     a tile folder, e.g. tiles\\thunderbird
  OVERLAY_DIR  files that take the place of TILE_DIR's (e.g. tile-test-together, holding only the changed files)
  WORLDS_DIR   worlds the test room hands out for a gateway trip (stage 2), served at /room-worlds/NAME
The test room page (build/page/test-room.html) is served at /test-room.html on the same origin as the tile, so its buttons
can press the tile's stage 1 test hook (window.__blocksTogether). Nothing here is published: the tile folder never holds
the test room. Importable for the checks: start(tile_dir, overlay=None, port=0) -> (base URL, server)."""
import os, sys, json, threading, argparse, functools, http.server

HERE = os.path.dirname(os.path.abspath(__file__))

def start(tile_dir, overlay=None, port=0, room=os.path.join(HERE, 'page', 'test-room.html'), worlds=None):
    tile_dir = os.path.abspath(tile_dir)
    overlay = os.path.abspath(overlay) if overlay else None
    def pick(rel):
        for base in ([overlay] if overlay else []) + [tile_dir]:
            p = os.path.join(base, rel)
            if os.path.isfile(p): return p
        return None
    man = json.load(open(pick('manifest.json'), encoding='utf-8'))
    csp = man['resources']['/']['content-security-policy']
    types = {k: v['content-type'] for k, v in man['resources'].items()}
    class Hd(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split('?')[0].split('#')[0]
            if path == '/test-room.html':
                body, ctype, policy = open(room, 'rb').read(), 'text/html; charset=utf-8', None
            elif path.startswith('/room-worlds/') and worlds:
                from urllib.parse import unquote
                name = os.path.basename(unquote(path[len('/room-worlds/'):]))
                f = os.path.join(worlds, name)
                if not name or not os.path.isfile(f):
                    self.send_response(404); self.end_headers(); return
                body, ctype, policy = open(f, 'rb').read(), 'application/octet-stream', None
            else:
                rel = 'index.html' if path == '/' else path.lstrip('/')
                f = pick(rel.replace('/', os.sep)) if '..' not in rel else None
                if not f:
                    self.send_response(404); self.end_headers(); return
                body = open(f, 'rb').read()
                ctype = types.get('/' if rel == 'index.html' else '/' + rel, 'application/octet-stream')
                policy = csp
            self.send_response(200)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            if policy: self.send_header('Content-Security-Policy', policy)
            self.end_headers()
            self.wfile.write(body)
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), Hd)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{srv.server_address[1]}', srv

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('tile'); ap.add_argument('overlay', nargs='?'); ap.add_argument('--port', type=int, default=8095)
    ap.add_argument('--worlds')
    a = ap.parse_args()
    url, srv = start(a.tile, a.overlay, a.port, worlds=a.worlds)
    print(f'Test room: {url}/test-room.html?copies=2   (Ctrl+C to stop)')
    try: threading.Event().wait()
    except KeyboardInterrupt: pass
