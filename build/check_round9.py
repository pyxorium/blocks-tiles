"""Thunderbird Blocks, round 9: checks gateways (portals) and the pane's facing rule, through a test host on another origin.

Usage: python3 -I check_round9.py TILE_DIR TEST_HOST_HTML WORLDS_DIR OUT_PREFIX
  (WORLDS_DIR: the output of `portal_worlds.py WORLDS_DIR`: the shared test worlds and expected.json)
  - the tile's files within Robin's limits
  - every shared test world: the `gateways` message lists exactly the gateways expected.json names, in its order
    (the same file Raku's reader is checked against)
  - arriving through each gateway (world-load with arrive): one step out on the side expected.json names, facing
    away; where it names the start point, the player is at the start and the chat says "The gateway was closed; ...";
    `arrived` says which; no trip is set off by arriving
  - walking into a gateway (keys held, as a player does) sends gateway-entered { box, axis, at, facing, changed,
    uri }; walking out and in again sends it again; a block placed sets changed; a save clears it, and world-saved
    carries the gateways
  - step-out ("Stay") puts the player one step out, without a trip; save-world ("Save and go") saves the open world under
    its own name, world-saved following as for any save
  - notes: a host's note shows in the chat (yellow; control characters and colour codes dropped, at most 120 characters); with a host that
    isn't Raku, walking in shows "Gateways lead to other worlds in Raku." once per visit, and sends nothing
  - the welcome's world with arrive: the game starts one step out from that gateway
  - placing a pane (a simulated controller's LT): on open ground, facing north or south places the west-east pane
    (across the way the player looks), east or west the north-south pane; clicking a pillar's west or east side
    places the west-east pane whichever way the player faces (the version 6 case that was wrong); clicking an
    existing pane places the same kind; the inventory holds one pane (67, not 68)
  - a pane placed where the player stands sets nothing off (owner's preview, Dec 8: the note fired as he placed a pane
    in the doorway he stood in); stepping out and back in does
"""
import sys, os, io, json, gzip, struct, threading, http.server, functools
from PIL import Image
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from serve_tile import start as serve_tile
import portal_worlds as PW

TILE, HOSTHTML, WORLDS, OUTP = sys.argv[1:5]
EXPECTED = json.load(open(os.path.join(WORLDS, 'expected.json')))
results, shots = [], {}
def ok(label, cond, extra=''):
    results.append((bool(cond), label, extra))
    print(('PASS ' if cond else 'FAIL ') + label + (f'  [{extra}]' if extra else ''), flush=True)

man = json.load(open(os.path.join(TILE, 'manifest.json')))
files = ['index.html' if k == '/' else k.lstrip('/') for k in man['resources']]
sizes = [os.path.getsize(os.path.join(TILE, f)) for f in files]
ok("within Robin's limits (10 MiB a file, 25 MiB in all, 256 files)", max(sizes) <= 10 * 2**20 and sum(sizes) <= 25 * 2**20 and len(files) <= 256,
   f'{len(files)} files, {sum(sizes):,} bytes')

base, srv, _ = serve_tile(TILE)
hostdir = os.path.join(os.path.dirname(OUTP) or '.', 'testhost9'); os.makedirs(hostdir, exist_ok=True)
open(os.path.join(hostdir, 'index.html'), 'w').write(open(HOSTHTML).read())
for n in EXPECTED: open(os.path.join(hostdir, n + '.cw'), 'wb').write(open(os.path.join(WORLDS, n + '.cw'), 'rb').read())
# a doorway with no panes yet (for placing them) and open ground
b = PW.flat(); PW.gate_we(b, 20, 20, 30); b[b == PW.WE] = 0; PW.write_cw(os.path.join(hostdir, 'frame.cw'), b, (20, 13, 40, 0), PW.PANE_DEFS)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
hs = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=hostdir))
threading.Thread(target=hs.serve_forever, daemon=True).start()
HBASE = f'http://localhost:{hs.server_address[1]}/index.html'

PAD = """(() => {
  const pad = { id: 'Test pad (STANDARD GAMEPAD)', index: 0, connected: true, mapping: 'standard', timestamp: 1,
    buttons: Array.from({ length: 17 }, () => ({ pressed: false, touched: false, value: 0 })), axes: [0, 0, 0, 0] };
  navigator.getGamepads = () => [pad, null, null, null];
  window.__padButton = (i, on) => { pad.buttons[i] = { pressed: on, touched: on, value: on ? 1 : 0 }; pad.timestamp++; };
})();"""
PANES = '''(() => { const o = []; for (let x = 0; x < 64; x++) for (let z = 0; z < 64; z++) for (let y = 12; y < 18; y++) {
  const v = _Tile_TestGetBlock(x, y, z); if (v === 67 || v === 68) o.push([x, y, z, v]); } return o; })()'''

def close(a, b, tol=0.06): return all(abs(x - y) <= tol for x, y in zip(a, b))

with sync_playwright() as p:
    br = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader'])
    def page(mode, query=''):
        c = br.new_context(viewport={'width': 960, 'height': 540}); c.add_init_script(PAD); pg = c.new_page()
        pg.goto(f'{HBASE}?allow=allow-scripts allow-same-origin&{query}tile={base}/#{mode}'); pg.wait_for_timeout(11000)
        return c, pg
    def tf(pg): return pg.frames[1]
    def plog(pg): return pg.evaluate('portalLog')
    def player(pg): return tf(pg).evaluate('[0, 1, 2, 3].map(i => _Tile_TestPlayer(i))')
    def chat(pg, back=0): return tf(pg).evaluate(f'UTF8ToString(_Tile_TestChatLine({back}))')
    def load(pg, name, extra=None, wait=3000):
        pg.evaluate(f'fetch("{name}.cw").then(r => r.arrayBuffer()).then(b => sendWorld("{name}.cw", b, null, {json.dumps(extra or {})}))')
        pg.wait_for_timeout(wait)
    def press(pg, i, hold=120, after=800):
        tf(pg).evaluate(f'__padButton({i}, true)'); pg.wait_for_timeout(hold); tf(pg).evaluate(f'__padButton({i}, false)'); pg.wait_for_timeout(after)
    def save_as(pg, name):
        pg.frame_locator('#t').locator('canvas').focus(); pg.keyboard.press('Escape'); pg.wait_for_timeout(900)
        pg.mouse.click(480 + 160, 270 + 50); pg.wait_for_timeout(1000)
        for _ in range(24): pg.keyboard.press('Backspace')
        pg.keyboard.type(name); pg.wait_for_timeout(300)
        pg.mouse.click(480, 290); pg.wait_for_timeout(3500)
        pg.keyboard.press('Escape'); pg.wait_for_timeout(500)

    # 1. the shared test worlds: gateways found and grouped, and where a traveller arrives
    c, pg = page('portals', 'world=one-door.cw&uri=at%3A%2F%2Fdid%3Aplc%3Atest%2Fcafe.thunderbird.blocks.world%2Fone&')
    first = [m for m in plog(pg) if m['kind'] == 'gateways']
    ok('the welcome\'s world: a gateways message right after it opens', first and first[0]['list'] == [{k: g[k] for k in ('box', 'axis')} for g in EXPECTED['one-door']['gateways']],
       json.dumps(first[:1]))
    grouping_ok, arrive_bad, starts = True, [], {}
    for name, exp in EXPECTED.items():
        n0 = len(plog(pg)); load(pg, name)
        got = [m for m in plog(pg)[n0:] if m['kind'] == 'gateways']
        want = [{k: g[k] for k in ('box', 'axis')} for g in exp['gateways']]
        same = bool(got) and got[-1]['list'] == want
        grouping_ok &= same
        if not same: print('   ', name, 'got', got[-1]['list'] if got else None, 'want', want)
        starts[name] = player(pg)
    ok(f'all {len(EXPECTED)} shared test worlds: the gateways listed exactly as expected.json (kinds, edges, thick, L, own ids, no definitions)', grouping_ok)
    n_arr = 0; bounced = False
    for name, exp in EXPECTED.items():
        for g in exp['gateways']:
            n0 = len(plog(pg)); n_arr += 1
            load(pg, name, {'arrive': {'box': g['box'], 'axis': g['axis']}}, wait=3500)
            pos = player(pg); new = plog(pg)[n0:]
            arrived = [m for m in new if m['kind'] == 'arrived']
            bounced |= any(m['kind'] == 'gateway-entered' for m in new)
            if g['arrive'] == 'start':
                good = close(pos[:3], starts[name][:3]) and arrived and arrived[-1]['placed'] is False and chat(pg).startswith('&eThe gateway was closed')
            else:
                good = close(pos[:3], g['arrive']['pos']) and abs(((pos[3] - g['arrive']['yaw'] + 180) % 360) - 180) < 0.5 and arrived and arrived[-1]['placed'] is True
            if not good: arrive_bad.append((name, g['box'], g['arrive'], [round(v, 2) for v in pos], arrived, chat(pg)))
    ok(f'arriving through each of the {n_arr} gateways: one step out on the expected side, facing away (or the start point with the note)', not arrive_bad, str(arrive_bad)[:600])
    ok('arriving never sets off a trip (no gateway-entered after any arrival)', not bounced)

    # 2. walking in, the changed flag, saving
    load(pg, 'one-door', {'uri': 'at://did:plc:test/cafe.thunderbird.blocks.world/one'})
    tf(pg).evaluate('_Tile_TestMove(20.5, 13, 33.5, 0, 0)'); pg.wait_for_timeout(500)
    n0 = len(plog(pg))
    pg.frame_locator('#t').locator('canvas').focus(); pg.keyboard.down('w'); pg.wait_for_timeout(1100); pg.keyboard.up('w'); pg.wait_for_timeout(600)
    ent = [m for m in plog(pg)[n0:] if m['kind'] == 'gateway-entered']
    shots['walked into the doorway'] = Image.open(io.BytesIO(pg.screenshot()))
    e = ent[0] if ent else {}
    ok('walking north into the doorway (keys held) sends gateway-entered once', len(ent) == 1, str(ent))
    ok('gateway-entered: the box and axis, the pane walked into, facing north, changed false, the world\'s address',
       e.get('box') == {'min': [20, 13, 30], 'max': [20, 14, 30]} and e.get('axis') == 'we' and e.get('at', [0])[0] == 20 and e.get('at', [0, 0, 0])[2] == 30
       and e.get('facing') == 'north' and e.get('changed') is False and e.get('uri') == 'at://did:plc:test/cafe.thunderbird.blocks.world/one', str(e))
    tf(pg).evaluate('_Tile_TestMove(20.5, 13, 32.5, 0, 0)'); pg.wait_for_timeout(400)
    tf(pg).evaluate('_Tile_TestMove(20.5, 13, 30.5, 0, 0)'); pg.wait_for_timeout(400)
    ent2 = [m for m in plog(pg)[n0:] if m['kind'] == 'gateway-entered']
    ok('walking out and in again sends it again', len(ent2) == 2, str(len(ent2)))
    # a block placed (the controller's LT, aiming at the ground to the east)
    tf(pg).evaluate('_Tile_TestMove(25.5, 13, 36.5, 90, 45)'); pg.wait_for_timeout(300)
    tf(pg).evaluate('_Tile_TestHold(1)'); press(pg, 0); press(pg, 6)
    tf(pg).evaluate('_Tile_TestMove(20.5, 13, 32.5, 0, 0)'); pg.wait_for_timeout(400)
    tf(pg).evaluate('_Tile_TestMove(20.5, 13, 30.5, 0, 0)'); pg.wait_for_timeout(400)
    ent3 = [m for m in plog(pg)[n0:] if m['kind'] == 'gateway-entered']
    ok('after a block is placed, gateway-entered says changed: true', ent3 and ent3[-1].get('changed') is True, str(ent3[-1:] ))
    tf(pg).evaluate('_Tile_TestMove(20.5, 13, 34.5, 0, 0)'); pg.wait_for_timeout(400)
    save_as(pg, 'door2')
    sv = [m for m in plog(pg) if m['kind'] == 'world-saved']
    ok('world-saved carries the gateways', sv and sv[-1].get('gateways') == [{'box': {'min': [20, 13, 30], 'max': [20, 14, 30]}, 'axis': 'we'}], str(sv[-1:]))
    tf(pg).evaluate('_Tile_TestMove(20.5, 13, 32.5, 0, 0)'); pg.wait_for_timeout(400)
    tf(pg).evaluate('_Tile_TestMove(20.5, 13, 30.5, 0, 0)'); pg.wait_for_timeout(400)
    ent4 = [m for m in plog(pg)[n0:] if m['kind'] == 'gateway-entered']
    ok('after saving, changed is false again', ent4 and ent4[-1].get('changed') is False, str(ent4[-1:]))
    # "Save and go" (G7): the host asks the game to save the world it has open, under its own name
    tf(pg).evaluate('_Tile_TestMove(25.5, 13, 36.5, 90, 45)'); pg.wait_for_timeout(300)
    tf(pg).evaluate('_Tile_TestHold(1)'); press(pg, 6)
    n_saved = len([m for m in plog(pg) if m['kind'] == 'world-saved'])
    pg.evaluate("send('save-world', {})"); pg.wait_for_timeout(3500)
    sv2 = [m for m in plog(pg) if m['kind'] == 'world-saved']
    ok('save-world: the game saves the world it has open under its own name (world-saved, with its gateways)',
       len(sv2) == n_saved + 1 and sv2[-1]['name'] == 'door2.cw' and sv2[-1].get('gateways'), str(sv2[-1:]))
    tf(pg).evaluate('_Tile_TestMove(20.5, 13, 32.5, 0, 0)'); pg.wait_for_timeout(400)
    tf(pg).evaluate('_Tile_TestMove(20.5, 13, 30.5, 0, 0)'); pg.wait_for_timeout(400)
    ent5 = [m for m in plog(pg)[n0:] if m['kind'] == 'gateway-entered']
    ok('...and changed is false again after it', ent5 and ent5[-1].get('changed') is False, str(ent5[-1:]))
    tf(pg).evaluate('_Tile_TestMove(20.5, 13, 34.5, 0, 0)'); pg.wait_for_timeout(400)
    # 3. step-out ("Stay")
    n1 = len(plog(pg))
    pg.evaluate("send('step-out', { box: { min: [20, 13, 30], max: [20, 14, 30] }, axis: 'we' })"); pg.wait_for_timeout(1200)
    pos = player(pg); new = plog(pg)[n1:]
    ok('step-out puts the player one step out (the south side, nearer the start), facing away, without a trip',
       close(pos[:3], [20.5, 13, 31.5]) and abs(pos[3] - 180) < 0.5 and any(m['kind'] == 'arrived' and m['placed'] for m in new)
       and not any(m['kind'] == 'gateway-entered' for m in new), f'{[round(v, 2) for v in pos]} {new}')
    pg.evaluate("send('step-out', { box: { min: ['x'], max: null } })"); pg.wait_for_timeout(600)
    ok('a step-out with a broken box is ignored', close(player(pg)[:3], pos[:3]))
    # 4. a host's note
    pg.evaluate("send('note', { text: 'This doesn\\'t lead anywhere yet.' })"); pg.wait_for_timeout(500)
    ok('a note from the host shows as a yellow line in the game\'s chat', chat(pg) == "&eThis doesn't lead anywhere yet.", chat(pg))
    pg.evaluate("send('note', { text: 'A\\u0007B&cC & D' + 'x'.repeat(300) })"); pg.wait_for_timeout(500)
    ok('a note\'s control characters and colour codes are dropped and it is cut at 120 characters',
       chat(pg).startswith('&eA BcC & D') and len(chat(pg)) == 122, chat(pg)[:20] + f' {len(chat(pg))}')
    # 5. the welcome's world with arrive
    c.close()
    c, pg = page('portals', 'world=two-gates.cw&arrive=' + json.dumps({'box': EXPECTED['two-gates']['gateways'][1]['box'], 'axis': 'ns'}) + '&')
    pos = player(pg); want = EXPECTED['two-gates']['gateways'][1]['arrive']
    ok('the welcome\'s world with arrive: the game starts one step out from that gateway', close(pos[:3], want['pos']) and abs(pos[3] - want['yaw']) < 0.5, f'{pos} {want}')
    c.close()

    # 6. a host that isn't Raku: the note, once per visit, and nothing sent
    c, pg = page('gift', 'world=one-door.cw&')
    for _ in range(2):
        tf(pg).evaluate('_Tile_TestMove(20.5, 13, 32.5, 0, 0)'); pg.wait_for_timeout(400)
        tf(pg).evaluate('_Tile_TestMove(20.5, 13, 30.5, 0, 0)'); pg.wait_for_timeout(500)
    lines = [chat(pg, i) for i in range(4)]
    ok('another host: walking in shows "Gateways lead to other worlds in Raku." once per visit',
       lines.count('&eGateways lead to other worlds in Raku.') == 1, str(lines))
    ok('another host: no gateway-entered sent', not any(m['kind'] == 'gateway-entered' for m in plog(pg)))
    c.close()

    # 7. placing panes
    c, pg = page('portals', 'world=frame.cw&')
    press(pg, 0); press(pg, 0)
    ok('the inventory holds one pane (67, not 68)', tf(pg).evaluate('_Tile_TestInventoryHas(67) && !_Tile_TestInventoryHas(68)'))
    facing = {}
    for yaw in (0, 90, 180, 270):
        tf(pg).evaluate('_Tile_TestHold(67)'); tf(pg).evaluate(f'_Tile_TestMove(40.5, 13, 40.5, {yaw}, 45)'); pg.wait_for_timeout(300)
        b0 = tf(pg).evaluate(PANES); press(pg, 6); facing[yaw] = [x for x in tf(pg).evaluate(PANES) if x not in b0]
    ok('open ground: facing north or south places the west-east pane, east or west the north-south pane (across the way you look)',
       [v[0][3] if len(v) == 1 else None for v in (facing[0], facing[90], facing[180], facing[270])] == [68, 67, 68, 67], str(facing))
    tf(pg).evaluate('_Tile_TestHold(67)'); tf(pg).evaluate('_Tile_TestMove(20.5, 13, 30.9, 70, 25)'); pg.wait_for_timeout(400)
    b0 = tf(pg).evaluate(PANES); press(pg, 6); side = [x for x in tf(pg).evaluate(PANES) if x not in b0]
    ok('in the doorway, turned east toward the pillar: the west-east pane, across the doorway (version 6 put it along the passage)',
       len(side) == 1 and side[0][0] == 20 and side[0][2] == 30 and side[0][3] == 68, str(side))
    tf(pg).evaluate('_Tile_TestHold(67)'); tf(pg).evaluate('_Tile_TestMove(20.5, 13, 31.2, 330, 20)'); pg.wait_for_timeout(400)
    b0 = tf(pg).evaluate(PANES); press(pg, 6); side2 = [x for x in tf(pg).evaluate(PANES) if x not in b0]
    ok('head-on, aiming at the west pillar\'s inner side: the west-east pane', len(side2) == 1 and side2[0][3] == 68, str(side2))
    # clicking an existing pane's top, standing to the east of it (facing west would give the north-south pane on the ground)
    tf(pg).evaluate('_Tile_TestHold(67)'); tf(pg).evaluate('_Tile_TestMove(22.5, 13, 30.5, 270, 25)'); pg.wait_for_timeout(400)
    b0 = tf(pg).evaluate(PANES); press(pg, 6); top = [x for x in tf(pg).evaluate(PANES) if x not in b0]
    ok('clicking an existing pane places the same kind (a west-east pane, though facing west)', len(top) == 1 and top[0][3] == 68, str(top))
    ok('placing panes where the player stands (the doorway cases above) sends no gateway-entered',
       not any(m['kind'] == 'gateway-entered' for m in plog(pg)), str([m for m in plog(pg) if m['kind'] == 'gateway-entered'])[:300])
    tf(pg).evaluate('_Tile_TestHold(67)'); tf(pg).evaluate('_Tile_TestMove(50.5, 13, 50.5, 0, 89)'); pg.wait_for_timeout(400)
    b0 = tf(pg).evaluate(PANES); press(pg, 6); feet = [x for x in tf(pg).evaluate(PANES) if x not in b0]
    pg.wait_for_timeout(600)
    ok('a pane placed in the block the player stands in: there, and no gateway-entered', feet and feet[0][:3] == [50, 13, 50]
       and not any(m['kind'] == 'gateway-entered' for m in plog(pg)), str(feet))
    tf(pg).evaluate('_Tile_TestMove(50.5, 13, 52.5, 0, 0)'); pg.wait_for_timeout(400)
    tf(pg).evaluate('_Tile_TestMove(50.5, 13, 50.5, 0, 0)'); pg.wait_for_timeout(600)
    ok('stepping out and back into that pane sends gateway-entered', sum(m['kind'] == 'gateway-entered' for m in plog(pg)) == 1)
    tf(pg).evaluate('_Tile_TestMove(20.5, 14.2, 36.5, 0, 8)'); pg.wait_for_timeout(1200)
    shots['panes placed in the doorway'] = Image.open(io.BytesIO(pg.screenshot()))
    c.close()

    # 8. Fancy lighting for returning players (G19): a player whose options.txt is from before round 8 (no lighting
    # line) gets Fancy once; a player who picked a mode keeps it. options.txt is put in the game's IndexedDB store
    # (as the game keeps it between visits), then the tile opened again in the same browser.
    OPTS = "new TextDecoder().decode(CCFS.readFile('options.txt'))"
    PUT = '''(text) => new Promise((res, rej) => {
      const path = CCFS.resolvePath('options.txt');
      const rq = indexedDB.open('/classicube', 21);
      rq.onerror = () => rej('open');
      rq.onsuccess = () => { const db = rq.result; const t = db.transaction(['FILE_DATA'], 'readwrite');
        t.objectStore('FILE_DATA').put({ timestamp: new Date(), mode: 32768, contents: new TextEncoder().encode(text) }, path);
        t.oncomplete = () => { db.close(); res(path); }; t.onerror = () => rej('put'); };
    })'''
    c = br.new_context(viewport={'width': 960, 'height': 540}); pg = c.new_page()
    def reopen():
        global pg
        pg.close(); pg = c.new_page()
        pg.goto(f'{HBASE}?allow=allow-scripts allow-same-origin&tile={base}/#portals'); pg.wait_for_timeout(11000)
    pg.goto(f'{HBASE}?allow=allow-scripts allow-same-origin&tile={base}/#portals'); pg.wait_for_timeout(11000)
    o0 = tf(pg).evaluate(OPTS)
    ok('lighting: a first visit gets Fancy (as round 8)', 'gfx-lightingmode=Fancy' in o0, o0.replace('\n', ' | '))
    old = 'viewdist=400\ngui-showfps=False\ndefaulttexpack=Winter.zip\n'      # a player from before round 8
    tf(pg).evaluate(PUT, old); reopen()
    o1 = tf(pg).evaluate(OPTS)
    ok('lighting: a returning player with no lighting line gets Fancy, the rest kept',
       'gfx-lightingmode=Fancy' in o1 and 'defaulttexpack=Winter.zip' in o1 and 'viewdist=400' in o1, o1.replace('\n', ' | '))
    tf(pg).evaluate(PUT, 'viewdist=400\ngfx-lightingmode=Classic\n'); reopen()
    o2 = tf(pg).evaluate(OPTS)
    ok('lighting: a player who picked Classic keeps Classic', 'gfx-lightingmode=Classic' in o2 and 'Fancy' not in o2, o2.replace('\n', ' | '))
    tf(pg).evaluate(PUT, 'viewdist=400\nGFX-LightingMode=Classic\n'); reopen()
    o3 = tf(pg).evaluate(OPTS)
    ok('lighting: the choice is found in any letter case, as the game reads it', 'Fancy' not in o3, o3.replace('\n', ' | '))
    c.close()
    br.close()

w = 960; cols = 2; names = list(shots); rows = max(1, (len(names) + cols - 1) // cols)
sheet = Image.new('RGB', (cols * w // 2, rows * 290), (30, 30, 30))
from PIL import ImageDraw
dr = ImageDraw.Draw(sheet)
for i, n in enumerate(names):
    x, y = (i % cols) * w // 2, (i // cols) * 290
    sheet.paste(shots[n].convert('RGB').resize((480, 270)), (x, y + 20)); dr.text((x + 4, y + 4), n, fill=(255, 255, 255))
sheet.save(OUTP + '-sheet.png')
passed = sum(1 for r in results if r[0])
print(f'{passed} of {len(results)} passed')
