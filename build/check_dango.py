"""Dango Blocks, stage 3: checks the tile through a stand-in host on another origin, in Chromium, under the tile's own policy
and Robin's (robin-csp.txt).

Usage: python3 -I check_dango.py TILE_DIR EXPECTED_V1_JSON OUT_PREFIX [part ...]
  files    what ships (eleven packs, three tunes, the generator; Robin's limits); the generator gives every recorded
           version 1 world byte for byte in this browser (EXPECTED_V1_JSON: dango/test/expected-v1.json)
  start    no host: the fixed Meadow (seed 64) from above, turning from the first second (DG60); no pet, and no Pet line in
           the menu; the turn back about a second after a drag; Walk in glides (DG61) and ends at the arrival spot, the
           clouds and the view distance as they were; a click goes straight down; "View from above" glides back too
  world    New world: Land and Colour, the pack follows the colour, the typed seed, the tea room for everyone (DG51); Back
           puts the home, its pack and its picture back
  list     the block list: the furniture in every world, one of each four-way piece, the game's own flowers and mushrooms
           left out (DG66); a wall turns to suit the way you face
  music    nothing before the first click; Little hops first; each choice plays its own tune, Off none (DG49)
  home     a pet's home: its land from the hatch date, its colour, its room's furniture and picture; saved with home: true;
           handed back it opens from above and Walk in ends where they stood, facing the way they were (DG80); another
           world opens on the ground, with its own owner's picture, or ours; the frame goes when its wall does
  pet      it keeps near and in view on a real walk; pops back when left behind; comes in by the door; waits while you fly
           and dive; floats; waits at the foot of a ladder; can't be walled in or dug under
  pat      a breaking click on it is a pat, the block behind safe, also while the button stays down; a wall between: no pat; a
           placing click goes through; a quick tap on a phone pats it; "Pet: off" in the menu, told to the host and kept
  odd      a sheet nobody can read, a taller pet, unknown colours and furniture: the tile still starts
Each part opens its own pages. prove_dango.py breaks the tile and shows these catch it."""
import sys, os, io, json, base64, hashlib, math, threading, http.server, functools, gzip, struct
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from serve_tile import start as serve_tile

TILE, EXPECTED, OUTP = sys.argv[1:4]; PARTS = sys.argv[4:] or ['files', 'start', 'world', 'list', 'music', 'home', 'pet', 'pat', 'odd']
results = []
def ok(label, cond, extra=''):
    results.append((bool(cond), label)); print(('PASS ' if cond else 'FAIL ') + label + (f'  [{extra}]' if extra != '' else ''), flush=True)

# ---- a pet of our own drawing (nobody's art): a ball with a face, in the sheets' shape ----
def sheet(top=10, colour=(150, 120, 210)):
    im = Image.new('RGBA', (72, 96)); d = ImageDraw.Draw(im)
    for row in range(4):
        for col in range(3):
            x, y = col * 24, row * 24 + (1 if col == 1 else 0)
            d.ellipse((x + 5, y + top, x + 18, y + 21), fill=colour + (255,))
            if row != 3: d.point([(x + 9, y + 16), (x + 14, y + 16)], fill=(20, 20, 40, 255))
    b = io.BytesIO(); im.save(b, 'PNG'); return b.getvalue()
def flat_picture(colour):
    b = io.BytesIO(); Image.new('RGB', (128, 96), colour).save(b, 'PNG'); return b.getvalue()
def nm(n): e = n.encode(); return struct.pack('>H', len(e)) + e
def flat_world():       # 64 x 32 x 64, grass on dirt, a pond three deep, spawn in the middle
    W, H, L = 64, 32, 64; blocks = bytearray(W * H * L)
    for y in range(H):
        v = 7 if y == 0 else 3 if y < 12 else 2 if y == 12 else 0
        if v: blocks[y * W * L:(y + 1) * W * L] = bytes([v]) * (W * L)
    for y in (10, 11, 12):
        for z in range(40, 58):
            for x in range(6, 26): blocks[(y * L + z) * W + x] = 9
    nbt = (b'\x0a' + nm('ClassicWorld') + b'\x01' + nm('FormatVersion') + b'\x01' + b'\x07' + nm('UUID') + struct.pack('>i', 16) + bytes(16)
           + b'\x02' + nm('X') + struct.pack('>h', W) + b'\x02' + nm('Y') + struct.pack('>h', H) + b'\x02' + nm('Z') + struct.pack('>h', L)
           + b'\x0a' + nm('Spawn') + b'\x02' + nm('X') + struct.pack('>h', 32) + b'\x02' + nm('Y') + struct.pack('>h', 13) + b'\x02' + nm('Z') + struct.pack('>h', 32) + b'\x00'
           + b'\x07' + nm('BlockArray') + struct.pack('>i', len(blocks)) + bytes(blocks) + b'\x00')
    return gzip.compress(nbt)
HATCH = '2026-11-23T15:39:06.585Z'
SLOTS = [{'place': p, 'item': i, 'variant': v} for p, i, v in (('floor-left', 'tv', 'lavender'), ('floor-back', 'desk', 'oak'), ('on-floor-back-1', 'comicStack', 'pastel'), ('wall:48,32', 'stainedGlassWindow', 'jewel'), ('front:100', 'guitar', 'butter'), ('back:30', 'spaceship', 'chrome'))]
def pet(**o): return dict({'name': 'Test pet', 'color': 'ink', 'hatchedAt': HATCH, 'room': {'slots': SLOTS}, 'picture': {'bytes': flat_picture((250, 60, 60))},
                           'sheet': {'bytes': sheet(), 'columns': 3, 'rows': 4, 'frameWidth': 24, 'frameHeight': 24, 'animationSpeed': 200}}, **o)

HOST = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><style>body{margin:0;background:#222}iframe{border:0;display:block;width:100vw;height:100vh}</style>
<iframe id=t sandbox="allow-downloads allow-forms allow-modals allow-same-origin allow-scripts"></iframe><script>
var W=null,log=[],saved=[];function real(v){if(v&&v.$b64){var b=atob(v.$b64),u=new Uint8Array(b.length);for(var i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return u.buffer}
if(Array.isArray(v))return v.map(real);if(v&&typeof v==='object'){var o={};for(var k in v)o[k]=real(v[k]);return o}return v}
function send(k,f){document.getElementById('t').contentWindow.postMessage({action:'tiles-protocol-down-blocks-payload',payload:Object.assign({kind:k},real(f||{}))},'*')}
addEventListener('message',function(e){var d=e.data;if(!d||d.action!=='tiles-protocol-up-blocks-payload')return;var m=d.payload;
if(m.kind==='world-saved'){saved.push(m);log.push({kind:m.kind,name:m.name,home:m.home,pack:m.pack,recipe:m.recipe})}else log.push(m);if(m.kind==='hello'&&W)send('welcome',W)});
function go(u,w){W=w;document.getElementById('t').src=u}</script>"""
class Q(http.server.BaseHTTPRequestHandler):
    def do_GET(self): b = HOST.encode(); self.send_response(200); self.send_header('content-type', 'text/html'); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
hs = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Q); threading.Thread(target=hs.serve_forever, daemon=True).start()
base, _, _ = serve_tile(TILE, extra_csp=open(os.path.join(HERE, 'robin-csp.txt')).read().strip())
def js(v):
    if isinstance(v, (bytes, bytearray)): return {'$b64': base64.b64encode(v).decode()}
    if isinstance(v, dict): return {k: js(x) for k, x in v.items()}
    if isinstance(v, list): return [js(x) for x in v]
    return v
expected = json.load(open(EXPECTED))
START = {'generator': 'dango', 'version': 1, 'seed': 64, 'choices': {'land': 'meadow', 'colour': 'dango'}}

class Tile:
    """one page with the tile in it"""
    def __init__(self, b, welcome=None, walk=True, size=(960, 540), **kw):
        self.ctx = b.new_context(viewport={'width': size[0], 'height': size[1]}, **kw); self.pg = self.ctx.new_page(); self.errs = []
        self.pg.on('pageerror', lambda e: 'requestPointerLock' in str(e) or self.errs.append(str(e)))   # hosts refuse it, by design (F2)
        self.pg.goto(f'http://localhost:{hs.server_address[1]}/'); self.pg.evaluate('([u,w])=>go(u,w)', [base + '/', js(welcome)])
        for _ in range(120):
            self.wait(250)
            try:
                if self.ev("typeof Module!=='undefined'&&!!Module._Tile_TestRoll&&Module._Tile_WorldSizeX()>0"): break
            except Exception: pass
        self.up = self.pg.evaluate('performance.now()'); self.wait(300)
        if walk:
            self.wait(1500)          # the page takes worlds from the host only once the first has settled
            if self.roll(0): self.ev('Module.tileRoll.walkIn()'); self.wait(500); self.click(480, 200); self.until('Module._Tile_TestRoll(0)===0', 9000)
            else: self.pg.mouse.click(480, 5); self.wait(150); self.ev('Module._Tile_TestMenu(1)')      # the keys into the tile
            self.wait(700)
    @property
    def fr(self): return self.pg.frames[1]
    def ev(self, s, a=None): return self.fr.evaluate(s, a) if a is not None else self.fr.evaluate(s)
    def wait(self, ms): self.pg.wait_for_timeout(ms)
    def until(self, s, ms=8000):
        for _ in range(ms // 100):
            if self.ev(s): return True
            self.wait(100)
        return False
    def roll(self, i): return self.ev(f'Module._Tile_TestRoll({i})')
    def pet(self, i): return self.ev(f'Module._Tile_TestPet({i})')
    def petat(self): return self.ev('[0,1,2].map(i=>Module._Tile_TestPet(i))')
    def me(self): return self.ev('[0,1,2,3,4].map(i=>Module._Tile_TestPlayer(i))')
    def far(self): p, m = self.petat(), self.me(); return math.hypot(p[0] - m[0], p[2] - m[2])
    def block(self, x, y, z): return self.ev(f'Module._Tile_TestGetBlock({x},{y},{z})')
    def put(self, x, y, z, b): self.ev(f'Module._Tile_TestPlace({x},{y},{z},{b})')
    def move(self, x, y, z, yaw=0, pitch=0, ms=500): self.ev(f'Module._Tile_TestMove({x},{y},{z},{yaw},{pitch})'); self.wait(ms)
    def aim(self):        # look at the pet
        p, m = self.petat(), self.me(); dx, dz = p[0] - m[0], p[2] - m[2]; dy = p[1] + 0.35 - (m[1] + 1.625)
        self.move(m[0], m[1], m[2], math.degrees(math.atan2(dx, -dz)) % 360, -math.degrees(math.atan2(dy, math.hypot(dx, dz))), 250)
    def run(self, s): self.ev(f'Module._Tile_TestPetRun({s})')
    def click(self, x, y, button='left'): self.pg.mouse.move(x, y); self.wait(80); self.pg.mouse.click(x, y, button=button); self.wait(200)
    def state(self): return self.ev('Module.tileRoll.state()')
    def settle(self): self.wait(150); self.until('!Module.tileRoll.state().busy', 20000); self.wait(300)
    def sent(self, kind): return self.pg.evaluate('k=>log.filter(m=>m.kind===k)', kind)
    def send(self, kind, f): self.pg.evaluate('([k,f])=>send(k,f)', [kind, js(f)])
    def shot(self, n): self.pg.screenshot(path=f'{OUTP}-{n}.png')
    def close(self, label): ok(f'{label}: no errors on the page', not self.errs, '; '.join(self.errs)[:200]); self.ctx.close()
def near(a, b, t): return all(abs(x - y) <= t for x, y in zip(a, b))
def turn(a, b): return abs((a - b + 180) % 360 - 180)

def files(b):
    man = json.load(open(os.path.join(TILE, 'manifest.json'))); names = ['index.html' if k == '/' else k.lstrip('/') for k in man['resources']]
    sizes = [os.path.getsize(os.path.join(TILE, f)) for f in names]
    packs = ['dango-' + c for c in ('dango', 'lavender', 'mint', 'peach', 'sky', 'butter', 'rose', 'ink')] + ['storybook', 'winter', 'mandala']
    ok('eleven packs and three tunes ship, each labelled', all(open(os.path.join(TILE, f), 'rb').read(8) == b'TBLOCKS1' for f in [f'static/packs/{p}.zip.bin' for p in packs] + [f'static/music/{m}.ogg.bin' for m in ('little-hops', 'lullaby', 'tea-room')]))
    ok("within Robin's limits (10 MiB a file, 25 MiB in all, 256 files)", max(sizes) <= 10 * 2**20 and sum(sizes) <= 25 * 2**20 and len(names) <= 256, f'{len(names)} files, {sum(sizes):,} bytes')
    ok('every file in the folder is in the manifest', sorted(names + ['manifest.json']) == sorted(os.path.relpath(os.path.join(r, f), TILE).replace(os.sep, '/') for r, _, fs in os.walk(TILE) for f in fs))
    ok('the manifest names Dango Blocks', man['name'] == 'Dango Blocks')
    t = Tile(b, walk=False)
    sys.path.insert(0, HERE)
    import subprocess
    code = "import('" + 'file://' + os.path.join(HERE, '..', 'dango', 'test', 'recipes.mjs') + "').then(m=>console.log(JSON.stringify(m.RECIPES)))"
    recipes = json.loads(subprocess.run(['node', '-e', code], capture_output=True, text=True).stdout)
    got = t.ev("""async rs=>{const o={};for(const k in rs){const r=DangoGen.roll(rs[k].recipe,rs[k].house);const h=await crypto.subtle.digest('SHA-256',r.cw);o[k]=Array.from(new Uint8Array(h)).map(x=>x.toString(16).padStart(2,'0')).join('')}return o}""", recipes)
    want = {k: (v if isinstance(v, str) else v.get('sha256') or v.get('sha')) for k, v in expected.items()}
    same = sum(got.get(k) == want[k] for k in want); ok("the tile's generator gives every recorded version 1 world byte for byte", same == len(want) and same >= 32, f'{same} of {len(want)}')
    t.close('files')

def start(b):
    t = Tile(b, walk=False)
    ok('with no host: the start screen, from above', t.roll(0) == 1 and t.roll(1) == 1); a = t.roll(7); t.wait(700); c = t.roll(7)
    ok('the view turns from the first second, with no pause (DG60)', t.roll(11) == 1000 and a > 0 and c > a, f'{a} then {c}, hundredths of a degree')
    s = t.state(); ok('it is the fixed Meadow, seed 64, in the Dango pack (DG65)', s['recipe'] == START and s['pack'] == 'dango-dango' and not s['atHome'], json.dumps(s['recipe']))
    ok('its line says so', t.ev('Module.tileRoll.text(11)') == 'Meadow · Dango · seed 64'); t.shot('start')
    m = t.pg.mouse; m.move(480, 200); m.down(); m.move(560, 230, steps=4); t.wait(150); held = t.roll(10); m.up(); t.wait(300); still = t.roll(11); back = t.until('Module._Tile_TestRoll(11)>0', 3000); quick = t.until('Module._Tile_TestRoll(11)===1000', 1700)
    ok('a drag holds the view; let go, it turns again about a second later (DG60)', held == 1 and still == 0 and back and quick)
    clouds = 96; at = t.ev("(()=>{const w=DangoGen.roll(DangoGen.START_RECIPE);return [w.spawn.x+.5,w.spawn.y,w.spawn.z+.5,w.spawn.yaw*360/256,w.spawn.pitch*360/256]})()")
    t.click(378, 490); seen = []
    for _ in range(60):
        seen.append((t.roll(13), t.roll(1)))
        if not t.roll(0): break
        t.wait(120)
    mids = [s for s, _ in seen if 0 < s < 1001]
    ok('Walk in is a glide, not a jump (DG61)', len(mids) >= 4 and mids == sorted(mids) and any(sc == 5 for _, sc in seen), f'{len(mids)} steps seen'); t.wait(600)
    me = t.me(); ok('it ends at the arrival spot, facing the house', near(me[:3], at[:3], 0.6) and turn(me[3], at[3]) < 2 and turn(me[4], at[4]) < 2 and t.roll(1) == 0, f'{[round(v, 1) for v in me]} for {at}')
    ok('the clouds and the view distance are as they were', t.roll(2) == clouds and t.roll(14) == 400, f'{t.roll(2)}, {t.roll(14)}'); t.shot('landed')
    ok('no pet without one', t.pet(3) == 0 and t.ev('Module.tilePet.state().has') is False)
    t.pg.keyboard.press('Escape'); t.wait(500); t.shot('menu-no-pet'); t.click(640, 345); t.wait(500)
    ok('"View from above..." in the pause menu', t.roll(1) == 4 and t.roll(0) == 1); t.click(480, 490); t.wait(500); g = t.roll(13); t.click(300, 200); done = t.until('Module._Tile_TestRoll(0)===0', 700)
    ok('its Walk in glides too, and a click goes straight down', g > 0 and done, str(g)); ok('back exactly where you stood', near(t.me()[:3], me[:3], 0.05) and turn(t.me()[3], me[3]) < 0.1)
    t.close('start')

NW = {'land': (480, 170), 'colour': (480, 220), 'seed': (480, 270), 'roll': (378, 330), 'walk': (582, 330), 'back': (480, 495)}
def world(b):
    t = Tile(b, {'host': 'raku', 'username': 'Ada', 'worlds': True, 'pet': pet()}); here = t.me(); t.put(97, 40, 97, 45)
    t.ev('Module._Tile_TestRollEnter()'); t.settle(); s = t.state()
    ok('New world opens on the pet\'s colour, a Meadow (DG25)', t.roll(1) == 2 and s['choices'] == {'land': 'meadow', 'colour': 'ink'} and s['pack'] == 'dango-ink'); t.shot('new-world')
    ok('the tea room stands in a roll, and our own picture hangs there (DG51)', t.block(95, 24, 94) == 120 and s['picture'] == 'dango', str(t.block(95, 24, 94)))
    t.ev('Module.tileRoll.cycle(1,1)'); t.settle(); s = t.state(); ok('Colour: the next one, and the pack follows it (DG29)', s['choices']['colour'] == 'dango' and s['pack'] == 'dango-dango', s['pack'])
    seen = []
    for _ in range(3): t.ev('Module.tileRoll.cycle(0,1)'); t.settle(); seen.append(t.ev('Module.tileRoll.text(0)'))
    ok('Land: Woods, Cove, Meadow', seen == ['Land: Woods', 'Land: Cove', 'Land: Meadow'], str(seen))
    seed = t.state()['seed']; t.ev('Module.tileRoll.roll()'); t.settle(); ok('Roll changes only the seed', t.state()['seed'] != seed and t.state()['choices'] == {'land': 'meadow', 'colour': 'dango'})
    t.ev("Module.tileRoll.seed('4417')"); t.settle(); ok('a typed seed rolls that world (DG84)', t.state()['shown']['seed'] == 4417)
    t.ev('Module.tileRoll.back()'); t.wait(1200); s = t.state()
    ok('Back: the home again, its pack and its picture, what was built, where you stood', s['home'] == 'Home of Test pet.cw' and s['pack'] == 'dango-ink' and s['picture'] == 'room' and t.block(97, 40, 97) == 45 and near(t.me()[:3], here[:3], 0.3) and t.roll(0) == 0, json.dumps(s['pack']))
    t.ev('Module._Tile_TestRollEnter()'); t.settle(); t.ev('Module.tileRoll.cycle(0,1)'); t.settle(); t.ev('Module.tileRoll.walkIn()'); t.wait(500); t.click(480, 200); t.until('Module._Tile_TestRoll(0)===0'); t.wait(1500); s = t.state()
    ok('Walk in a rolled Woods: no longer the home, and the pet comes along', s['home'] is None and s['recipe']['choices']['land'] == 'woods' and t.pet(3) == 1 and t.far() < 7, f'{t.far():.1f} blocks off')
    t.ev('Module._Tile_SaveWorld()'); t.wait(2500); w = t.sent('world-saved'); ok('saved, it carries its recipe and its colour, and is not the home', len(w) == 1 and not w[0].get('home') and w[0]['recipe'] == s['recipe'] and w[0]['pack'] == 'dango-ink', json.dumps(w)[:160]); t.close('world')

def listed(b):
    t = Tile(b, {'host': 'raku', 'username': 'Ada', 'worlds': True, 'world': {'name': 'flat.cw', 'bytes': flat_world()}}); has = lambda i: t.ev(f'Module._Tile_TestInventoryHas({i})')
    ok('a plain world opens on the ground, with no view from above', t.roll(0) == 0)
    pieces = [100, 104, 108, 109, 111, 113, 114, 117, 123, 135, 139, 140, 142, 148, 149, 150, 154, 158, 166, 169, 178, 210]; miss = [i for i in pieces if not has(i)]
    ok('the house and furniture are in the block list, in a world that has none', not miss, str(miss)); no = [i for i in (37, 38, 39, 40, 101, 102, 103, 136, 137, 151, 179, 213) if has(i)]
    ok("the game's own flowers and mushrooms, and the other three ways of each piece, are left out (DG66)", not no, str(no)); ok('the meadow flower stays', has(131) and has(128))
    got = []
    for yaw, z in ((0, 20), (90, 24), (180, 28), (270, 36)):
        t.ev('Module._Tile_TestHold(100)'); t.move(32.5, 13, z + .5, yaw, 50); t.click(480, 270, 'right'); t.wait(300); m = t.me()
        got.append(next((b for d in (1, 2) for b in [t.block(int(m[0] + math.sin(math.radians(yaw)) * d), 13, math.floor(m[2] - math.cos(math.radians(yaw)) * d))] if b), 0))
    ok('a wall turns to suit the way you face: north, east, south, west', got == [100, 103, 101, 102], str(got)); t.close('list')

def music(b):
    t = Tile(b, walk=False); played = "(()=>{if(!window.__m){window.__m=[];const p=Module.tileMusic.play;Module.tileMusic.play=(k,i)=>{window.__m.push(k);return p(k,i)}}return window.__m})()"
    t.ev(played); t.ev('Module._Tile_MusicTestTimes(1,1,1,1)'); t.wait(2500); ok('nothing before the first click', t.ev(played) == [])
    t.ev('Module.tileRoll.walkIn()'); t.wait(300); t.click(480, 200); t.until('Module._Tile_TestRoll(0)===0'); t.click(480, 200); t.wait(3500); ok('after it, Little hops, the default (DG49)', t.ev(played)[:1] == [1], str(t.ev(played)))
    for i, want, name in ((1, 2, 'Lullaby'), (2, 4, 'Tea room')):
        n = len(t.ev(played)); t.ev(f'Module._Tile_MusicSetChoice({i})'); t.wait(4000); got = t.ev(played)[n:]; ok(f'{name}: its own tune', got and set(got) == {want}, str(got))
    t.wait(500); ok('the tune is really playing', t.ev('Module.tileMusic.playing()')); n = len(t.ev(played)); t.ev('Module._Tile_MusicSetChoice(4)'); t.wait(3500); ok('Off: quiet', len(t.ev(played)) == n and not t.ev('Module.tileMusic.playing()')); t.close('music')

def home(b):
    w = {'host': 'raku', 'username': 'Ada', 'worlds': True, 'pet': pet()}; t = Tile(b, w, walk=False); s = t.state()
    ok("a pet's home: from above, its land from the hatch date, in its colour (DG9, DG59)", t.roll(1) == 1 and s['atHome'] and s['recipe']['seed'] == 1732643716 and s['recipe']['choices'] == {'land': 'meadow', 'colour': 'ink'} and s['pack'] == 'dango-ink', json.dumps(s['recipe']))
    ok('its name in the line', t.ev('Module.tileRoll.text(11)') == 'Home of Test pet'); t.wait(1200); t.ev('Module.tileRoll.walkIn()'); t.wait(300); t.click(480, 200); t.until('Module._Tile_TestRoll(0)===0'); t.wait(500)
    ok("its room: the television, the desk, the comics on it, the glass, the guitar; what we haven't drawn left out", [t.block(93, 24, 93), t.block(98, 24, 93), t.block(99, 24, 93), t.block(98, 25, 93) or t.block(99, 25, 93)] == [111, 113, 114, 115], str([t.block(93, 24, 93), t.block(98, 24, 93), t.block(99, 24, 93), t.block(98, 25, 93)]))
    t.move(96.5, 24, 98.3, 0, 0, 1200); ok("the pet's own room hangs on the back wall (DG23)", t.pet(9) == 1); t.shot('house')
    def red(): im = Image.open(io.BytesIO(t.pg.screenshot())).convert('RGB'); r, g, bl = im.getpixel((480 + 30, 270 - 20)); return r > 1.6 * g and r > 1.6 * bl, (r, g, bl)
    ok('and it is that picture', red()[0], str(red()[1])); t.put(96, 25, 92, 0); t.wait(300); ok('dig out the wall and the picture goes', t.pet(9) == 0); t.put(96, 25, 92, 100); t.wait(300); ok('put it back and it hangs again', t.pet(9) == 1)
    t.put(94, 24, 97, 154); t.move(94.6, 24, 96.4, 137, 11, 700); t.ev('Module._Tile_SaveWorld()'); t.wait(2500); m = t.sent('world-saved')
    ok('saved: home: true, its recipe, its colour (DG18, DG42)', len(m) == 1 and m[0].get('home') is True and m[0]['recipe']['seed'] == 1732643716 and m[0]['pack'] == 'dango-ink', json.dumps(m)[:150])
    data = base64.b64decode(t.pg.evaluate("(()=>{const u=new Uint8Array(saved[0].bytes);let s='';for(const c of u)s+=String.fromCharCode(c);return btoa(s)})()")); t.close('home')
    t = Tile(b, dict(w, world={'name': 'Home of Test pet.cw', 'bytes': data, 'pack': 'dango-ink', 'home': True, 'uri': 'at://x/y/z'}), walk=False)
    ok('a saved home opens from above too (DG80)', t.roll(1) == 1 and t.state()['atHome'] and t.state()['recipe'] is None and t.state()['picture'] == 'room', json.dumps(t.state()['pack']))
    t.wait(1500); t.click(378, 490); t.wait(400); g = t.roll(13); t.click(480, 200); t.until('Module._Tile_TestRoll(0)===0'); t.wait(600); me = t.me()
    ok('Walk in glides to where they stood, facing the way they were', g > 0 and near(me[:3], (94.5, 24, 96.5), 0.35) and turn(me[3], 137) < 2.5 and turn(me[4], 11) < 2.5, str([round(v, 1) for v in me])); ok('as they left it', t.block(94, 24, 97) == 154)
    t.ev('Module._Tile_TestRollEnter()'); t.settle(); t.ev('Module.tileRoll.back()'); t.wait(1000); ok('New world and Back: still the home', t.state()['home'] == 'Home of Test pet.cw' and t.state()['picture'] == 'room')
    t.send('world-load', {'name': 'theirs.cw', 'bytes': data, 'pack': 'dango-mint', 'picture': {'bytes': flat_picture((40, 220, 60))}}); t.wait(2500); s = t.state()
    ok("someone else's: straight in, in their colour, their own picture (DG30, DG42)", t.roll(0) == 0 and s['home'] is None and s['pack'] == 'dango-mint' and s['picture'] == 'room'); t.move(96.5, 24, 98.3, 0, 0, 1000)
    im = Image.open(io.BytesIO(t.pg.screenshot())).convert('RGB').getpixel((510, 250)); ok('which is theirs, not yours', im[1] > 1.4 * im[0], str(im)); ok('and your pet came along (DG20)', t.pet(3) == 1 and t.far() < 6, f'{t.far():.1f}')
    t.send('world-load', {'name': 'plain.cw', 'bytes': data}); t.wait(2500); ok('no picture given: our own dango hangs there', t.state()['picture'] == 'dango' and t.pet(9) == 1)
    t.send('world-load', {'name': 'flat.cw', 'bytes': flat_world()}); t.wait(2000); ok('no house, no picture', t.pet(9) == 0)
    t.send('world-load', {'name': 'Home of Test pet.cw', 'bytes': data, 'pack': 'dango-ink', 'home': True}); t.wait(2500); ok('the home handed over later opens from above too', t.roll(1) == 1 and t.state()['atHome'] and t.state()['pack'] == 'dango-ink'); t.close('saved home')

def pets(b):
    t = Tile(b, {'host': 'raku', 'username': 'Ada', 'worlds': True, 'pet': pet()}); me = t.me(); t.wait(900)
    ok('on landing it is near, on your level and in view', t.pet(3) == 1 and 1 < t.far() < 6.5 and abs(t.petat()[1] - me[1]) < 1.2 and t.pet(14) < 1.3, f'{t.far():.1f} off, {t.pet(14):.2f} rad from the middle')
    for label, turns, least in (('a gentle walk', (180, 165, 170, 190, 200, 185), 0.7), ('a winding one', (180, 140, 100, 60, 20, 340, 20, 60), 0.5)):
        dist, view = [], []; t.move(97.5, 24, 104.5, 180, 0, 900); t.run(3)          # by the keys, on the lawn, twice
        for i, yaw in enumerate(turns * 2):
            if i == len(turns): t.pg.keyboard.up('w'); t.move(97.5, 24, 104.5, 180, 0, 900); t.run(3)
            m = t.me(); t.move(m[0], m[1], m[2], yaw, 0, 30); t.pg.keyboard.down('w')
            for _ in range(11): t.wait(150); dist.append(t.far()); view.append(t.pet(14) < 0.85)
        t.pg.keyboard.up('w'); m = t.me()
        ok(f'{label}: it keeps near, and in view most of the way (DG35)', math.hypot(m[0] - 97.5, m[2] - 104.5) > 15 and max(dist) < 10.5 and sum(view) / len(view) > least, f'{max(dist):.1f} blocks off at most, in view {100 * sum(view) / len(view):.0f}%')
    d, v, spots = [], 0, []
    for _ in range(120): t.run(0.5); d.append(t.far()); v += t.pet(14) < 0.9; spots.append(tuple(t.petat()))
    ok('when you stand still it potters about nearby', max(d) < 8 and min(d) > 0.9 and v / 120 > 0.6 and len(set((round(x), round(z)) for x, _, z in spots)) >= 4, f'{min(d):.1f} to {max(d):.1f} blocks off, in view {100 * v / 120:.0f}%')
    # left behind
    p = t.petat(); t.move(96.5, 24, 106.5, 0, 0, 200); t.ev(f'Module._Tile_TestPetAt(96.5,{p[1]},126.5)'); t.wait(1700); ok('left ten blocks behind, it pops back beside you (DG3)', t.far() < 6, f'{t.far():.1f}')
    # in by the door: you walk in and stop at the back
    t.move(96.5, 24, 106.5, 0, 0, 200); t.ev('Module._Tile_TestPetAt(99.5,24,103.5)'); t.run(1); path = []; t.pg.keyboard.down('w')
    for i in range(70):
        if t.me()[2] < 95.5: t.pg.keyboard.up('w')
        t.wait(60); path.append(t.petat())
    t.pg.keyboard.up('w'); walls = [q for q in path if t.block(math.floor(q[0]), 24, math.floor(q[2])) in range(100, 108)]
    steps = max(math.hypot(p[0] - q[0], p[2] - q[2]) for p, q in zip(path, path[1:]))
    ok('into the house after you, by the door, never through a wall', t.me()[2] < 96 and t.pet(12) == 1 and not walls and steps < 1.5 and any(95.9 < q[0] < 97.1 and 98.9 < q[2] < 100.1 for q in path), f'{t.far():.1f} off, longest step {steps:.1f}')
    t.move(96.5, 24, 95.0, 180, 0, 200); t.pg.keyboard.down('w'); t.wait(2600); t.pg.keyboard.up('w'); t.wait(1500)
    ok('and out again', t.me()[2] > 101 and t.pet(12) == 0 and t.far() < 7.5, f'{t.far():.1f}')
    # walled in, and dug out from under
    for x in range(97, 102):
        for z in range(106, 111):
            for y in range(24, 28): t.put(x, y, z, 0)
            t.put(x, 23, z, 1)
    t.move(96.5, 24, 104.5, 160, 10, 300); t.ev('Module._Tile_TestPetAt(99.5,24,108.5)')
    for x, z in ((98, 108), (100, 108), (99, 107), (99, 109)):
        for y in (24, 25): t.put(x, y, z, 1)
    t.wait(400); boxed = near((t.petat()[0], t.petat()[2]), (99.5, 108.5), 0.6); t.run(5); q = t.petat(); ok('walled in, it pops back beside you (DG86)', boxed and not near((q[0], q[2]), (99.5, 108.5), 0.6) and t.far() < 6, f'{t.far():.1f}')
    for x, z in ((98, 108), (100, 108), (99, 107), (99, 109)):
        for y in (24, 25): t.put(x, y, z, 0)
    for deep in (3, 9):
        for x in range(97, 102):
            for z in range(106, 111):
                for y in range(12, 24): t.put(x, y, z, 1)
        t.ev('Module._Tile_TestPetAt(99.5,24,108.5)')
        for y in range(24 - deep, 24): t.put(99, y, 108, 0)
        low = 24
        for _ in range(60): t.run(0.1); low = min(low, t.petat()[1])
        ok(f'dug out from under, {deep} deep: it comes back up beside you', t.petat()[1] > 23.4 and t.far() < 7, f'as low as {low:.1f}, then {t.petat()[1]:.1f}')
    for y in range(12, 24): t.put(99, y, 108, 1)
    t.ev('Module._Tile_TestPetAt(98.5,24,106.5)'); t.put(98, 24, 106, 1); t.run(1.5); q = t.petat(); ok('a block put down where it sits: it hops out of the way, on it or beside it', t.block(98, 24, 106) == 1 and t.block(math.floor(q[0]), math.floor(q[1] + .1), math.floor(q[2])) != 1, str([round(v, 1) for v in q])); t.close('pet, at home')

    t = Tile(b, {'host': 'raku', 'username': 'Ada', 'worlds': True, 'pet': pet(), 'world': {'name': 'flat.cw', 'bytes': flat_world()}}); t.move(32.5, 13, 32.5, 0, 0, 900); ok("in any other world it is there too, pack or no pack", t.pet(3) == 1 and t.far() < 7.3, f'{t.far():.1f}')
    t.ev('Module._Tile_TestPetAt(34.5,13,30.5)'); t.pg.keyboard.press('z'); t.wait(200); t.move(32.5, 22, 32.5, 0, 30, 900); up = t.me()[1] > 18; [t.move(32.5 - 4 * i, 22, 32.5 - 4 * i, 0, 30, 250) for i in range(1, 6)]; t.wait(900); q = t.petat()
    ok('while you fly it stays on the ground where you took off (DG26)', up and t.pet(6) == 1 and q[1] == 13 and math.hypot(q[0] - 32.5, q[2] - 32.5) < 7.5, f'you {[round(v) for v in t.me()[:3]]}, it {[round(v) for v in q]}'); t.run(20); q = t.petat(); ok('pottering, not wandering off', math.hypot(q[0] - 32.5, q[2] - 32.5) < 7.5)
    t.move(12.5, 13, 12.5, 0, 0, 300); t.pg.keyboard.press('z'); t.wait(1500); ok('it pops up beside you when you land', t.pet(6) == 0 and t.far() < 6, f'{t.far():.1f}')
    t.move(16.5, 12.4, 48.5, 0, 0, 200); t.pg.keyboard.down(' '); t.wait(2500); ok('swimming: it floats behind you', t.pet(11) == 1 and t.far() < 7.5 and 12.5 < t.petat()[1] < 13.1, f'{t.petat()[1]:.2f}, {t.far():.1f} off'); t.pg.keyboard.up(' ')
    t.move(16.5, 10, 48.5, 0, 0, 1500); ok('dive, and it waits on top', t.pet(6) == 1 and t.petat()[1] > 12.5, f'{t.petat()[1]:.2f}')
    t.move(40.5, 13, 20.5, 0, 0, 1500)
    for x in range(38, 44):
        for z in range(16, 22): t.put(x, 18, z, 5)
    t.put(41, 18, 17, 0); t.put(41, 18, 18, 0); t.ev('Module._Tile_TestPetAt(38.5,13,23.5)'); t.move(39.5, 19, 20.5, 0, 0, 300); t.run(12); q = t.petat(); ok('up a ladder it can\'t climb: it waits below, pottering', q[1] < 14 and t.pet(3) == 1 and t.far() < 9 and t.pet(10) == 1, f'{[round(v, 1) for v in q]}')
    t.move(39.5, 13, 24.5, 0, 0, 300); t.run(5); ok('and comes along again when you are down', t.pet(10) == 0 and t.far() < 7); t.close('pet, elsewhere')

def pat(b):
    t = Tile(b, {'host': 'raku', 'username': 'Ada', 'worlds': True, 'pet': pet(), 'world': {'name': 'flat.cw', 'bytes': flat_world()}}); behind = [(x, y, 28) for x in range(30, 36) for y in (13, 14, 15)]
    def scene(): [t.put(*c, 1) for c in behind]; t.move(32.5, 13, 32.5, 0, 0, 200); t.ev('Module._Tile_TestPetAt(32.5,13,29.6)'); t.wait(100); t.aim()
    whole = lambda: all(t.block(*c) == 1 for c in behind)
    scene(); t.pg.mouse.move(480, 270); t.pg.mouse.click(480, 270); t.wait(250); ok('a breaking click on it: a hop and a heart, the block behind safe (DG7, DG86)', t.pet(5) == 1 and whole(), f'heart {t.pet(5)}'); t.shot('pat')
    t.wait(1600); scene(); t.pg.mouse.down(); t.wait(1800); t.pg.mouse.up(); ok('the button kept down on it breaks nothing either', whole())
    t.wait(1500); t.ev('Module._Tile_TestPetAt(36.5,13,34.5)'); t.move(32.5, 13, 30.5, 0, 10, 200); t.pg.mouse.click(480, 270); t.wait(300); ok('away from it, a click breaks as ever', not whole() and t.pet(5) == 0)
    scene(); [t.put(x, y, 30, 1) for x in (31, 32, 33) for y in (13, 14)]; t.aim(); t.pg.mouse.click(480, 270); t.wait(300); ok('through a wall there is no pat: the wall breaks', t.pet(5) == 0 and any(t.block(x, y, 30) == 0 for x in (31, 32, 33) for y in (13, 14))); [t.put(x, y, 30, 0) for x in (31, 32, 33) for y in (13, 14)]
    scene(); t.ev('Module._Tile_TestHold(45)'); t.aim(); t.pg.mouse.click(480, 270, button='right'); t.wait(500); put = [c for c in ((x, y, 29) for x in (31, 32, 33) for y in (13, 14)) if t.block(*c) == 45]; ok('a placing click goes straight through it', len(put) == 1 and t.pet(5) == 0, str(put))
    t.run(1); q = t.petat(); ok('and it is not left inside the block', t.block(math.floor(q[0]), math.floor(q[1] + .1), math.floor(q[2])) != 45, str([round(v, 1) for v in q]))
    t.pg.keyboard.press('Escape'); t.wait(600); t.shot('menu-pet'); t.click(480, 345); t.wait(300); ok('"Pet: off" in the menu, and the host hears (DG81)', [m['on'] for m in t.sent('pet-switched')] == [False] and t.pet(3) == 0, str(t.sent('pet-switched'))); t.shot('menu-pet-off')
    t.ev('Module._Tile_TestMenu(1)'); t.wait(500); ok('off, it is gone from the world', t.pet(3) == 0); t.pg.keyboard.press('Escape'); t.wait(500); t.click(480, 345); t.ev('Module._Tile_TestMenu(1)'); t.wait(800); ok('on again, it is back beside you', t.pet(3) == 1 and t.far() < 6 and [m['on'] for m in t.sent('pet-switched')] == [False, True]); t.close('pat')
    t = Tile(b, {'host': 'raku', 'username': 'Ada', 'pet': pet(), 'petOn': False}); t.wait(500); ok('a host that remembers it off: it stays off', t.pet(3) == 0 and t.ev('Module.tilePet.state().has')); t.close('petOn: false')
    # a phone: the tap is under the finger, not in the middle of the view
    t = Tile(b, {'host': 'raku', 'username': 'Ada', 'pet': pet(), 'world': {'name': 'flat.cw', 'bytes': flat_world()}}, size=(720, 405), has_touch=True, is_mobile=True, user_agent='Mozilla/5.0 (Linux; Android 14; SM-S911B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Mobile Safari/537.36')
    t.move(32.5, 13, 32.5, 0, 12, 300); t.ev('Module._Tile_TestPetAt(33.9,13,28.9)'); t.wait(150); sumb = t.ev('Module._Tile_TestWorldSum()')
    me, q = t.me(), t.petat(); fov = 70; f = 1 / math.tan(math.radians(fov / 2)); pit = math.radians(12); dx, dy, dz = q[0] - me[0], q[1] + .35 - me[1] - 1.625, me[2] - q[2]
    depth = dz * math.cos(pit) - dy * math.sin(pit); upw = dy * math.cos(pit) + dz * math.sin(pit); X = 360 + dx / depth * f * 202.5; Y = 202.5 - upw / depth * f * 202.5
    t.shot('phone'); t.pg.touchscreen.tap(X, Y); t.wait(300); ok('a quick tap on it, wherever it is on the screen, is a pat', t.pet(5) == 1 and t.ev('Module._Tile_TestWorldSum()') == sumb, f'tapped {X:.0f}, {Y:.0f}')
    t.wait(1700); t.pg.touchscreen.tap(250, 150); t.wait(300); ok('a tap elsewhere is not', t.pet(5) == 0); t.close('phone')

def odd(b):
    for label, p, has in (('a sheet nobody can read', pet(sheet={'bytes': b'not a picture', 'frameWidth': 24, 'frameHeight': 24}), False), ('a pet with no sheet', {'name': 'x'}, False), ('a sheet too small for its frames', pet(sheet={'bytes': flat_picture((1, 2, 3)), 'frameWidth': 200, 'frameHeight': 200}), False),
                          ('a taller pet (a cap)', pet(sheet={'bytes': sheet(top=3), 'frameWidth': 24, 'frameHeight': 24, 'animationSpeed': 5}), True), ('an unknown colour, no hatch date, no room, a strange name', pet(color='ultraviolet', hatchedAt=None, room=None, name='<b>\u2603</b>/../..', picture={'bytes': b'x'}), True)):
        t = Tile(b, {'host': 'raku', 'username': 'Ada', 'worlds': True, 'pet': p}); s = t.state(); t.wait(500)
        ok(f'{label}: the tile starts' + (', the pet with it' if has else ', the tea room, no pet'), t.ev('Module.tilePet.state().has') is has and t.pet(3) == (1 if has else 0) and (s['recipe']['seed'] == 64) == (not has), json.dumps(s['home'])); t.close(label)

ALL = {'files': files, 'start': start, 'world': world, 'list': listed, 'music': music, 'home': home, 'pet': pets, 'pat': pat, 'odd': odd}
with sync_playwright() as p:
    for part in PARTS:
        b = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required']); print('--', part, flush=True)
        try: ALL[part](b)
        except Exception as e: ok(f'{part}: ran to the end', False, repr(e)[:300])
        b.close()
bad = [l for c, l in results if not c]
print(f'{len(results) - len(bad)} of {len(results)} passed' + (': FAILED ' + ' | '.join(bad) if bad else '')); sys.exit(1 if bad else 0)
