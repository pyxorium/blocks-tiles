"""Thunderbird Blocks: the moving comparison page for pack animations (claude/blocks-pack-animations-plan.md, PA6 A).
One self-contained HTML file: each pack's terrain.png and animations.png inside it, played on the game's own clock
(20 ticks a second; each animation advances exactly as ClassiCube's Animations_Apply does), the packs side by side.

Usage: python3 anim_page.py PACKS_DIR OUT.html "Round 1"
  PACKS_DIR holds storybook/, winter/, mandala/ (each with default.zip from make_pack.py), or the three zips as
  storybook.zip, winter.zip, mandala.zip.
The shading is a close guess at the game's (side faces darker, a night wall for the lights), not the game itself;
the real check is the local preview of the tiles (PA6 C).
"""
import base64, io, json, os, sys, zipfile

PACKS = [('storybook', 'Storybook'), ('winter', 'Winter'), ('mandala', 'Mandala')]


def read_pack(d, name):
    for p in (os.path.join(d, name, 'default.zip'), os.path.join(d, name + '.zip')):
        if os.path.exists(p):
            data = open(p, 'rb').read()
            if data[:8] == b'TBLOCKS1': data = data[8:]
            z = zipfile.ZipFile(io.BytesIO(data))
            return {n: z.read(n) for n in z.namelist()}
    raise SystemExit('no pack for %s in %s' % (name, d))

def anim_lines(txt):
    out = []
    for line in txt.decode().split('\n'):
        if not line or line.startswith('#'): continue
        tx, ty, fx, fy, size, n, delay = (int(p) for p in line.split(' '))
        out.append({'slot': ty * 16 + tx, 'fx': fx, 'fy': fy, 'size': size, 'n': n, 'delay': delay})
    return out

def uri(b): return 'data:image/png;base64,' + base64.b64encode(b).decode()


# Scenes: tile maps. Each layer is rows of characters; the legend says which slot a character draws and how
# (shade = how dark, as the game's light falls; 'full' = drawn at full brightness, like a lit torch).
SCENES = [
    {'id': 'lake', 'title': 'A lake from above', 'note': 'water (14) over a sand floor; grass and sand shore',
     'layers': [
         ['GGGGGGGG', 'GSSSSSSG', 'SSssssSS', 'SssssssS', 'SssssssS', 'SSssssSG', 'GSSSSSGG'],
         ['........', '........', '..wwww..', '.wwwwww.', '.wwwwww.', '..wwww..', '........']],
     'legend': {'G': [0, 1.0], 'S': [18, 1.0], 's': [18, 0.78], 'w': [14, 1.0]}},
    {'id': 'fall', 'title': 'A waterfall face', 'note': 'water (14) on a side face (the Mandala Waterfall too), stone behind',
     'layers': [
         ['CCbbCC', 'CCbbCC', 'CCbbCC', 'CCbbCC', 'CCbbCC', 'CCbbCC', 'CCbbCC'],
         ['..ww..', '..ww..', '..ww..', '..ww..', '..ww..', '..ww..', '..ww..']],
     'legend': {'C': [1, 0.8], 'b': [1, 0.5], 'w': [14, 0.8]}},
    {'id': 'lights', 'title': 'Lights against a dark wall', 'note': 'the light block (96) at full brightness, a wall at night',
     'layers': [
         ['BBBBBBBBB', 'BBBBBBBBB', 'BBBBBBBBB', 'PPPPPPPPP'],
         ['.........', '.........', '.L..L..L.', '.........']],
     'legend': {'B': [52, 0.3], 'P': [4, 0.35], 'L': [96, 'full']}},
    {'id': 'pane', 'title': 'A pane doorway in a gold frame', 'note': 'the pane face (97), translucent, a sunny meadow behind it',
     'layers': [
         ['KKKKKKK', 'KKKKKKK', 'KKKKKKK', 'KKKKKKK', 'KKKKKKK', 'KKKKKKK'],
         ['BBBBBBB', 'BgggggB', 'Bg...gB', 'Bg...gB', 'Bg...gB', 'BgDDDgB'],
         ['.......', '.......', '..ppp..', '..ppp..', '..ppp..', '.......']],
     'legend': {'K': ['sky', 1.0], 'B': [52, 0.8], 'g': [40, 0.8], 'D': [0, 1.0], 'p': [97, 1.0]},
     'sky': ['#8fc0ea', '#cfe6f6']},
    {'id': 'lava', 'title': 'Lava and fire', 'note': 'lava (30) in an obsidian rim; fire (38) on cobblestone, at dusk',
     'layers': [
         ['ddddddddd', 'ddddddddd', 'OOOOOOOOO', 'OlllllllO', 'OlllllllO', 'OOOOOOOOO'],
         ['.........', '.f..f..f.', '.........', '.........', '.........', '.........']],
     'legend': {'d': [16, 0.4], 'O': [37, 1.0], 'l': [30, 'full'], 'f': [38, 'full']}},
]
WIDE = {'id': 'wide', 'title': 'A wide patch, every tile in step',
        'note': 'the game shows one frame for every block of a kind at once: this is how a big lake and a row of lamps look',
        'layers': [
            ['S' * 24] + ['S' + 's' * 22 + 'S'] * 6 + ['S' * 24],
            ['.' * 24] + ['.' + 'w' * 22 + '.'] * 6 + ['.' * 24],
            ['.' * 24] * 7 + ['.L' * 12]],
        'legend': {'S': [18, 1.0], 's': [18, 0.78], 'w': [14, 1.0], 'L': [96, 'full']}}


PAGE = r'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Blocks pack animations: __TITLE__</title>
<style>
  :root { color-scheme: dark; }
  body { margin: 0; background: #1b1d22; color: #e6e3dc; font: 15px/1.45 system-ui, sans-serif; }
  header { position: sticky; top: 0; z-index: 2; background: #23262dee; border-bottom: 1px solid #3a3e48;
           padding: 10px 20px; display: flex; flex-wrap: wrap; gap: 10px 18px; align-items: center; }
  h1 { font-size: 17px; margin: 0 12px 0 0; font-weight: 600; }
  button, select { font: inherit; background: #343946; color: #f1ede4; border: 1px solid #4d5462; border-radius: 6px;
           padding: 4px 12px; cursor: pointer; }
  button:hover, select:hover { background: #414858; }
  button.on { background: #e9cf7a; color: #1b1d22; border-color: #e9cf7a; }
  .clock { font-variant-numeric: tabular-nums; color: #b9b4a8; min-width: 15em; }
  main { padding: 6px 20px 40px; }
  section { margin: 22px 0 8px; }
  h2 { font-size: 16px; margin: 0 0 2px; font-weight: 600; }
  .note { color: #a9a499; font-size: 13px; margin: 0 0 10px; }
  .row { display: flex; flex-wrap: wrap; gap: 26px; align-items: flex-start; }
  .pack { display: flex; flex-direction: column; gap: 6px; align-items: flex-start; }
  .pack b { font-weight: 600; font-size: 13px; color: #d8d2c4; }
  .pair { display: flex; gap: 10px; align-items: flex-start; }
  canvas { image-rendering: pixelated; image-rendering: crisp-edges; display: block; }
  .real { outline: 1px solid #3a3e48; }
  .stack { display: flex; flex-direction: column; gap: 14px; }
  table { border-collapse: collapse; font-size: 13px; margin-top: 6px; }
  td, th { padding: 3px 10px; border-bottom: 1px solid #343843; text-align: left; font-variant-numeric: tabular-nums; }
  th { color: #b9b4a8; font-weight: 500; }
  .strip canvas { outline: 1px solid #3a3e48; }
  .keys { color: #8f8a80; font-size: 12px; }
</style></head><body>
<header>
  <h1>Blocks pack animations: __TITLE__</h1>
  <button id="play">Pause</button>
  <button id="step" title="One game tick (0.05 s)">Step one tick</button>
  <span>Speed</span>
  <button data-speed="0.5">½×</button><button data-speed="1" class="on">1×</button><button data-speed="2">2×</button>
  <span>Enlarged</span>
  <select id="zoom"><option selected>3</option><option>4</option><option>6</option></select>
  <button id="restart" title="Back to the first tick: every animation on its still picture">Restart</button>
  <span class="clock" id="clock"></span>
  <span class="keys">Keys: space pause, . step, 1 2 3 speed</span>
</header>
<main id="main"></main>
<script>
const DATA = __DATA__;
const TICK_MS = 50;                       // the game ticks 20 times a second
let speed = 1, playing = true, ticks = 0, zoom = 3;

function loadImg(src) { return new Promise(r => { const i = new Image(); i.onload = () => r(i); i.src = src; }); }

async function setup() {
  for (const p of DATA.packs) {
    p.terrainImg = await loadImg(p.terrain);
    p.animImg = await loadImg(p.anims);
    p.atlas = document.createElement('canvas'); p.atlas.width = p.atlas.height = 256;
    p.actx = p.atlas.getContext('2d');
  }
  build(); restart();
  requestAnimationFrame(loop);
}

function restart() {
  ticks = 0;
  for (const p of DATA.packs) {
    p.actx.clearRect(0, 0, 256, 256); p.actx.drawImage(p.terrainImg, 0, 0);
    p.state = p.lines.map(() => ({ state: 0, delay: 0 }));
  }
  drawAll();
}

// One game tick, exactly as ClassiCube's Animations_Apply: a frame holds `delay` ticks after it is drawn.
function tick() {
  ticks++;
  for (const p of DATA.packs) {
    p.lines.forEach((a, i) => {
      const s = p.state[i];
      if (s.delay) { s.delay--; return; }
      s.state = (s.state + 1) % a.n; s.delay = a.delay;
      const x = (a.slot % 16) * 16, y = Math.floor(a.slot / 16) * 16;
      p.actx.clearRect(x, y, 16, 16);
      p.actx.drawImage(p.animImg, a.fx + s.state * a.size, a.fy, a.size, a.size, x, y, 16, 16);
    });
  }
}

const views = [];   // {pack, scene, real, big}
function el(tag, attrs = {}, kids = []) {
  const e = document.createElement(tag); Object.assign(e, attrs); kids.forEach(k => e.append(k)); return e;
}
function sceneSize(sc) { return [sc.layers[0][0].length * 16, sc.layers[0].length * 16]; }

function build() {
  const main = document.getElementById('main'); main.innerHTML = ''; views.length = 0;
  for (const sc of DATA.scenes) {
    const row = el('div', { className: 'row' });
    for (const p of DATA.packs) {
      const [w, h] = sceneSize(sc);
      const real = el('canvas', { className: 'real', width: w, height: h });
      const big = el('canvas', { width: w * zoom, height: h * zoom });
      views.push({ p, sc, real, big });
      row.append(el('div', { className: 'pack' }, [el('b', { textContent: p.title }), el('div', { className: 'pair' }, [real, big])]));
    }
    main.append(el('section', {}, [el('h2', { textContent: sc.title }), el('p', { className: 'note', textContent: sc.note }), row]));
  }
  // the wide patch: one pack under another, at twice the size
  const stack = el('div', { className: 'stack' });
  for (const p of DATA.packs) {
    const [w, h] = sceneSize(DATA.wide);
    const real = el('canvas', { className: 'real', width: w, height: h });
    const big = el('canvas', { width: w * 2, height: h * 2 });
    views.push({ p, sc: DATA.wide, real, big });
    stack.append(el('div', { className: 'pack' }, [el('b', { textContent: p.title + ' (real size, then twice)' }), el('div', { className: 'pair' }, [real, big])]));
  }
  main.append(el('section', {}, [el('h2', { textContent: DATA.wide.title }), el('p', { className: 'note', textContent: DATA.wide.note }), stack]));
  // the frames themselves, the current one marked, and the timings
  const strips = el('div', { className: 'stack strip' });
  for (const p of DATA.packs) {
    const c = el('canvas', { width: p.animImg.width * 3, height: p.animImg.height * 3 });
    p.strip = c;
    strips.append(el('div', { className: 'pack' }, [el('b', { textContent: p.title + ': animations.png, three times, the frame showing now outlined' }), c]));
  }
  const tbl = el('table');
  tbl.innerHTML = '<tr><th>Pack</th><th>Animation</th><th>Slot</th><th>Frames</th><th>Each frame</th><th>Loop</th></tr>' +
    DATA.packs.map(p => p.lines.map(a => `<tr><td>${p.title}</td><td>${DATA.names[p.id][a.slot] || ''}</td><td>${a.slot}</td><td>${a.n}</td>` +
      `<td>${((a.delay + 1) / 20).toFixed(2)} s</td><td>${(a.n * (a.delay + 1) / 20).toFixed(2)} s</td></tr>`).join('')).join('');
  main.append(el('section', {}, [el('h2', { textContent: 'The frames and their timing' }),
    el('p', { className: 'note', textContent: 'The first frame of each row is the still picture the game shows today (and on cards and screenshots).' }), strips, tbl]));
}

function shadeOf(v) { return v === 'full' ? 1 : v; }
function drawScene(v) {
  const { p, sc, real } = v; const ctx = real.getContext('2d'); ctx.imageSmoothingEnabled = false;
  ctx.clearRect(0, 0, real.width, real.height);
  for (const layer of sc.layers) {
    layer.forEach((rowStr, ty) => [...rowStr].forEach((ch, tx) => {
      const lg = sc.legend[ch]; if (!lg) return;
      const x = tx * 16, y = ty * 16;
      if (lg[0] === 'sky') {
        const g = ctx.createLinearGradient(0, 0, 0, real.height); g.addColorStop(0, sc.sky[0]); g.addColorStop(1, sc.sky[1]);
        ctx.fillStyle = g; ctx.fillRect(x, y, 16, 16); return;
      }
      const s = lg[0];
      // draw the tile through a little scratch canvas so shading darkens only this tile's own pixels
      const t = drawScene.tmp || (drawScene.tmp = Object.assign(document.createElement('canvas'), { width: 16, height: 16 }));
      const tc = t.getContext('2d'); tc.clearRect(0, 0, 16, 16);
      tc.drawImage(p.atlas, (s % 16) * 16, Math.floor(s / 16) * 16, 16, 16, 0, 0, 16, 16);
      const sh = shadeOf(lg[1]);
      if (sh < 1) {
        tc.globalCompositeOperation = 'source-atop';
        tc.fillStyle = `rgba(0,0,0,${1 - sh})`; tc.fillRect(0, 0, 16, 16);
        tc.globalCompositeOperation = 'source-over';
      }
      ctx.drawImage(t, x, y);
    }));
  }
  const big = v.big, bc = big.getContext('2d'); bc.imageSmoothingEnabled = false;
  bc.clearRect(0, 0, big.width, big.height); bc.drawImage(real, 0, 0, big.width, big.height);
}

function drawStrips() {
  for (const p of DATA.packs) {
    const c = p.strip, ctx = c.getContext('2d'); ctx.imageSmoothingEnabled = false;
    ctx.fillStyle = '#2a2d35'; ctx.fillRect(0, 0, c.width, c.height);
    ctx.drawImage(p.animImg, 0, 0, c.width, c.height);
    ctx.strokeStyle = '#e9cf7a'; ctx.lineWidth = 2;
    p.lines.forEach((a, i) => ctx.strokeRect((a.fx + p.state[i].state * 16) * 3 + 1, a.fy * 3 + 1, 46, 46));
  }
}

function drawAll() {
  views.forEach(drawScene); drawStrips();
  document.getElementById('clock').textContent =
    `tick ${ticks} · ${(ticks / 20).toFixed(2)} s game time · ${playing ? 'playing' : 'paused'} at ${speed}×`;
}

let last = null, acc = 0;
function loop(now) {
  if (last === null) last = now;
  const dt = now - last; last = now;
  if (playing) {
    acc += dt * speed;
    let n = 0;
    while (acc >= TICK_MS && n < 40) { tick(); acc -= TICK_MS; n++; }
    if (n) drawAll();
  }
  requestAnimationFrame(loop);
}

const playBtn = document.getElementById('play');
function setPlaying(on) { playing = on; playBtn.textContent = on ? 'Pause' : 'Play'; acc = 0; drawAll(); }
playBtn.onclick = () => setPlaying(!playing);
document.getElementById('step').onclick = () => { setPlaying(false); tick(); drawAll(); };
document.getElementById('restart').onclick = () => restart();
document.querySelectorAll('[data-speed]').forEach(b => b.onclick = () => {
  speed = +b.dataset.speed; document.querySelectorAll('[data-speed]').forEach(x => x.classList.toggle('on', x === b)); drawAll();
});
document.getElementById('zoom').onchange = e => { zoom = +e.target.value; build(); drawAll(); };
addEventListener('keydown', e => {
  if (e.key === ' ') { e.preventDefault(); setPlaying(!playing); }
  else if (e.key === '.') { setPlaying(false); tick(); drawAll(); }
  else if ('123'.includes(e.key)) document.querySelectorAll('[data-speed]')[+e.key - 1].click();
});
setup();
</script></body></html>
'''

NAMES = {'storybook': {96: 'Torch'}, 'winter': {96: 'Lantern'}, 'mandala': {96: 'Garden lamp'}}
COMMON = {14: 'Water', 97: 'Portal pane', 98: 'Pane edge', 30: 'Lava', 38: 'Fire'}


def main():
    d, out, title = sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else 'Round 1'
    packs = []
    for pid, ptitle in PACKS:
        f = read_pack(d, pid)
        packs.append({'id': pid, 'title': ptitle, 'terrain': uri(f['terrain.png']), 'anims': uri(f['animations.png']),
                      'lines': anim_lines(f['animations.txt'])})
    names = {pid: {**COMMON, **NAMES[pid]} for pid, _ in PACKS}
    data = {'packs': packs, 'scenes': SCENES, 'wide': WIDE, 'names': names}
    html = PAGE.replace('__TITLE__', title).replace('__DATA__', json.dumps(data, separators=(',', ':')))
    with open(out, 'w', newline='\n') as fh:
        fh.write(html)
    print('wrote', out, os.path.getsize(out), 'bytes')

if __name__ == '__main__':
    main()
