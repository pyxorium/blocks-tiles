"""Serve a tile folder over http with its manifest's policy (and optionally Robin's required policy)
as headers, and its manifest's content types (or every file as application/octet-stream, as
appmosphe.re labels them). Importable: start(tiledir, extra_csp=None, octet=False) -> base URL."""
import os, json, threading, http.server, functools

def start(tiledir, extra_csp=None, octet=False, port=0):
    tiledir = os.path.abspath(tiledir)
    man = json.load(open(os.path.join(tiledir, 'manifest.json')))
    csp = man['resources']['/']['content-security-policy']
    types = {k: v['content-type'] for k, v in man['resources'].items()}
    log = []
    class Hd(http.server.SimpleHTTPRequestHandler):
        def end_headers(self):
            self.send_header('Content-Security-Policy', csp)
            if extra_csp: self.send_header('Content-Security-Policy', extra_csp)
            self.send_header('Cache-Control', 'no-store')
            super().end_headers()
        def guess_type(self, path):
            rel = '/' + os.path.relpath(path, tiledir).replace(os.sep, '/')
            if rel.endswith('/index.html'): rel = '/'
            if octet and rel != '/': return 'application/octet-stream'
            return types.get(rel, 'application/octet-stream')
        def log_message(self, fmt, *args): log.append(self.path)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Hd, directory=tiledir))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{srv.server_address[1]}', srv, log
