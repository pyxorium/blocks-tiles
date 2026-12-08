// A test host for one tile, through a real tile loader (bundled per chain). ?chain=a|b&load=…&w=&h=[&worlds=1]
// worlds=1 (round 7, stage 3): answers the tile's hello as Raku will, { kind: 'welcome', v: 1, host: 'test', worlds: true },
// and keeps what each world-saved carries in window.savedMeta (the name, the file's size and first bytes, the world's
// size, the poster's type, size and first bytes, and (Mandala Blocks) the world's recipe).
import { TileMothership } from '@dasl/tile-loader';
import { MemoryTileLoader } from '@dasl/tile-loader/memory';
const q = new URLSearchParams(location.search);
const chain = q.get('chain'), load = q.get('load');
const W = +(q.get('w') || 960), H = +(q.get('h') || 540);
const UP = 'tiles-protocol-up-blocks-payload', DOWN = 'tiles-protocol-down-blocks-payload';
const worlds = q.get('worlds') === '1';
window.hostLog = [];
window.savedMeta = {};
const head = (b) => (b ? Array.from(new Uint8Array(b).slice(0, 4)) : null);
window.addEventListener('message', (ev) => {
  const d = ev.data;
  if (d && typeof d.action === 'string' && d.action.startsWith('tiles-protocol-up-')) window.hostLog.push({ action: d.action, kind: d.payload?.kind });
  if (!worlds || !d || d.action !== UP || !d.payload) return;
  const m = d.payload, frame = document.getElementById('tileframe');
  if (m.kind === 'hello' && frame) frame.contentWindow.postMessage({ action: DOWN, payload: { kind: 'welcome', v: 1, host: 'test', worlds: true } }, '*');
  if (m.kind === 'world-saved') {
    const p = m.poster;
    window.savedMeta[m.name] = { len: m.bytes ? m.bytes.byteLength : 0, head: head(m.bytes), size: m.size || null, recipe: m.recipe || null,
      poster: p ? { type: p.type, width: p.width, height: p.height, len: p.bytes ? p.bytes.byteLength : 0, head: head(p.bytes) } : null };
  }
});
(async () => {
  const ms = new TileMothership({ loadDomain: load });
  if (chain === 'b') ms.getLoadSource = () => `http://${load}/.well-known/web-tiles/`;   // 2.0.0 always says https
  ms.init();
  const mem = new MemoryTileLoader(); ms.addLoader(mem);
  const man = await (await fetch('/tile/manifest.json')).json();
  for (const [p, r] of Object.entries(man.resources)) {
    r.src = new Uint8Array(await (await fetch(p === '/' ? '/tile/index.html' : '/tile' + p)).arrayBuffer());
  }
  mem.addTile('tb', man);
  const tile = await ms.loadTile('memory://tb');
  let frame;
  if (chain === 'a') {
    frame = tile.renderContent(H);                      // Robin's current loader, as a host uses it by default
  } else {
    frame = tile.renderContent(600);                    // as Raku does (src/app.js): its attributes, TILE_POPUPS on
    frame.removeAttribute('style');
    frame.setAttribute('allow', '');
    frame.setAttribute('referrerpolicy', 'no-referrer');
    frame.style.border = '0'; frame.style.display = 'block';
    frame.style.height = H + 'px';
  }
  frame.style.width = W + 'px';
  frame.id = 'tileframe';
  document.body.append(frame);
  window.__ready = true;
})().catch((e) => { console.error(e); window.__err = String(e); });
