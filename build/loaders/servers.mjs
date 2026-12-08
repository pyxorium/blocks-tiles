// Starts the two loader chains and a host page server.
//   A: Robin's current loader: @dasl/tile-server 4.4.0's own router (dock, shuttle, worker) on *.tiles.localhost:5233
//   B: Raku's loading server: maze-tiles' loader replica (its index.js headers) serving Raku's own public\ files on *.tiles.localhost:5231
//   host: http://127.0.0.1:5240/a.html and /b.html, and the tile's files under /tile/
import http from 'node:http';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import express from 'express';
import { createTileLoadingRouter, hardenServer } from '@dasl/tile-server';
import { pathToFileURL } from 'node:url';
// LOADER_REPLICA: maze-tiles' test\browser\loader-replica.mjs; HOST_DIR: this folder
const { startLoaderReplica } = await import(pathToFileURL(process.env.LOADER_REPLICA).href);

const [TILE, RAKU_PUBLIC] = process.argv.slice(2);
const appA = express();
appA.set('trust proxy', 'loopback');
appA.use(createTileLoadingRouter('tiles.localhost'));
hardenServer(http.createServer({ maxHeaderSize: 1024 * 1024 }, appA).listen(5233, '127.0.0.1'));
await startLoaderReplica({ publicDir: RAKU_PUBLIC, port: 5231 });

const HOST = process.env.HOST_DIR;
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json' };
http.createServer(async (req, res) => {
  const u = new URL(req.url, 'http://x');
  try {
    let body, type;
    if (u.pathname === '/a.html' || u.pathname === '/b.html') {
      body = (await readFile(path.join(HOST, 'page.html'), 'utf8')).replace('BUNDLE', `/host-${u.pathname[1]}.js`); type = 'text/html';
    } else if (u.pathname.startsWith('/tile/')) {
      body = await readFile(path.join(TILE, u.pathname.slice(6))); type = 'application/octet-stream';
    } else {
      body = await readFile(path.join(HOST, u.pathname.slice(1))); type = TYPES[path.extname(u.pathname)] || 'application/octet-stream';
    }
    res.writeHead(200, { 'content-type': type, 'cache-control': 'no-store' }); res.end(body);
  } catch { res.writeHead(404); res.end(); }
}).listen(5240, '127.0.0.1');
console.log('ready');
