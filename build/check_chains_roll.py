"""Mandala Blocks, stage 3, under the two real loader chains (servers from loaders/servers.mjs running, with the
Mandala Blocks tile as its TILE; host bundles from loaders/host-src.js, as for check_chains.py):
  A  Robin's current loader: @dasl/tile-loader 5.1.0 + @dasl/tile-server 4.4.0
  B  Raku's loading server: @dasl/tile-loader 2.0.0 + the loading server's own public\\ files, framed as Raku frames tiles
For each: the tile runs; its hello reaches the host; the generator (mandala-gen.js, a plain script) runs inside the
tile's frame and the starting world is 4422 byte for byte; the start shows (the view from above, the start screen);
"New world" rolls another world; Walk in, then a save: world-saved reaches the host with the recipe.
Usage: python3 -I check_chains_roll.py OUT_PREFIX [a|b ...] [dango]   (default: both chains; dango: the servers' TILE is Dango
Blocks: its Meadow, seed 64, then the next land)
"""
import sys, json
from playwright.sync_api import sync_playwright

OUTP = sys.argv[1]
DANGO = 'dango' in sys.argv[2:]          # the servers' TILE is Dango Blocks
WHICH = [w for w in sys.argv[2:] if w != 'dango'] or ['a', 'b']
CHAINS = {'a': 'http://load.tiles.localhost:5233', 'b': 'load.tiles.localhost:5231'}
START = {'generator': 'mandala', 'version': 1, 'seed': 4422, 'choices': {'family': 'rivers', 'points': 8, 'palette': 'desert'}}
GEN, FILE, CYCLE, WANT = 'MandalaGen', 'Rivers - 8 points - Desert stone - seed 4422.cw', 2, ('palette', 'jade')
if DANGO:
    START = {'generator': 'dango', 'version': 1, 'seed': 64, 'choices': {'land': 'meadow', 'colour': 'dango'}}
    GEN, FILE, CYCLE, WANT = 'DangoGen', 'Meadow - Dango - seed 64.cw', 0, ('land', 'woods')
results = []
def ok(label, cond, extra=''):
    results.append(bool(cond)); print(('PASS ' if cond else 'FAIL ') + label + (f'  ({extra})' if extra else ''), flush=True)

ARGS = ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS)
    for chain in WHICH:
        tag = chain.upper()
        ctx = b.new_context(viewport={'width': 960, 'height': 540})
        pg = ctx.new_page(); logs = []
        pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}'))
        pg.goto(f'http://127.0.0.1:5240/{chain}.html?chain={chain}&load={CHAINS[chain]}&w=960&h=540&worlds=1')
        pg.wait_for_timeout(16000)
        ok(f'{tag}: the host loaded the tile', pg.evaluate('window.__err || null') is None and pg.evaluate('!!window.__ready'), pg.evaluate('window.__err || ""'))
        ok(f'{tag}: the tile\'s hello reached the host', any(e.get('kind') == 'hello' for e in pg.evaluate('hostLog')))
        tile = None
        for f in pg.frames:
            try:
                if f.evaluate('!!(window.' + GEN + ' && window.Module && Module.tileRoll)'): tile = f
            except Exception: pass
        ok(f'{tag}: the generator runs in the tile\'s frame (mandala-gen.js as a plain script)', tile is not None)
        if not tile:
            print('\n'.join(logs[-15:])); ctx.close(); continue
        same = tile.evaluate(f"""(() => {{
            const name = 'maps/{FILE}';
            const a = CCFS.readFile(name), b = {GEN}.roll({json.dumps(START)}).cw;
            return a.length === b.length && a.every((v, i) => v === b[i]); }})()""")
        ok(f'{tag}: the starting world is 4422, byte for byte', same)
        ok(f'{tag}: the start: the view from above and the start screen', tile.evaluate('[Module._Tile_TestRoll(0), Module._Tile_TestRoll(1)]') == [1, 1])
        pg.screenshot(path=f'{OUTP}-{chain}-start.png')
        tile.evaluate('Module._Tile_TestRollEnter()'); pg.wait_for_timeout(1500)
        tile.evaluate(f'Module.tileRoll.cycle({CYCLE}, 1)')
        tile.wait_for_function(f'!Module.tileRoll.state().busy && Module.tileRoll.state().shown.choices.{WANT[0]} === "{WANT[1]}"', timeout=30000)
        ok(f'{tag}: "New world" rolls another world in the loader ', tile.evaluate(f'Module.tileRoll.state().shown.choices.{WANT[0]}') == WANT[1],
           f'{tile.evaluate("Module.tileRoll.state().lastMs")} ms')
        tile.evaluate('Module.tileRoll.walkIn()'); pg.wait_for_timeout(1500)
        want = tile.evaluate('Module.tileRoll.state().recipe')
        tile.evaluate('Module._Tile_SaveWorld()'); pg.wait_for_timeout(4000)
        meta = pg.evaluate('savedMeta')
        got = [m.get('recipe') for m in meta.values()]
        ok(f'{tag}: world-saved reaches the host with the recipe', got and got[-1] == want and want['choices'][WANT[0]] == WANT[1], json.dumps(got[-1] if got else None))
        # (the loaders' own policies name 'webrtc' (A) and 'form-src' (B, the loading server's index.js), directives this
        # Chromium doesn't know: their messages, not the tile's; check_chains.py leaves out the same words)
        NOT_OURS = ("directive 'webrtc'", "directive 'form-src'")
        errs = [l for l in logs if l.startswith('error') and 'favicon' not in l and not any(s in l for s in NOT_OURS)]
        ok(f'{tag}: no errors in the tile', not errs, '; '.join(errs)[:300])
        ctx.close()
    b.close()
n = sum(results)
print(f'\n{n} of {len(results)} checks pass')
sys.exit(0 if n == len(results) else 1)
