"""Dango Blocks: shows that check_dango.py catches a broken tile. Breaks a copy of the tile one way at a time (the page, or
the game's source, rebuilt), runs the part that should notice, and looks for the check named.

Usage: python3 -I prove_dango.py TILE_DIR EXPECTED_V1_JSON WORK_DIR [--cc CLASSICUBE_DIR] [WORDS]
  CLASSICUBE_DIR  a checkout with the patch applied (its files are put back after); without it only the page's breaks run
  WORDS           only the breaks whose name holds these words"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); args = sys.argv[1:]; cc = None
if '--cc' in args: i = args.index('--cc'); cc = os.path.abspath(args[i + 1]); del args[i:i + 2]
TILE, EXPECTED, WORK = args[:3]; only = args[3] if len(args) > 3 else ''
PAGE, PET, WEB = 'tile-host.js', 'src/webclient/Tile_Pet.c', 'src/webclient/Tile_Web.c'
B = [   # name, file, from, to, part, words of the check that must fail
 ('the pack stays put', PAGE, 'showPack(packFor(got.recipe));', '', 'world', 'the pack follows it'),
 ("a roll with the pet's own room", PAGE, 'rollNow(recipeNow());      //', "rollNow(recipeNow(), { kind: 'room', slots: pet.slots });      //", 'world', 'the tea room stands in a roll'),
 ('Back forgets the pack', PAGE, 'setPackFile(b.file);', '', 'world', 'Back: the home again'),
 ('a saved home not told apart', PAGE, 'if (roll.home && !together.active()) m.home = true;', '', 'home', 'saved: home: true'),
 ('every world marked home', PAGE, 'if (roll.home && !together.active()) m.home = true;', 'm.home = true;', 'world', 'is not the home'),
 ('your picture in their house', PAGE, 'if (home) { roll.home = {}; pet.picture(pet.own); return; }', 'if (home) roll.home = {}; pet.picture(pet.own); return;', 'home', 'theirs, not yours'),
 ('the flowers left in the list', PAGE, 'unlisted: [37, 38, 39, 40].concat(', 'unlisted: [].concat(', 'list', 'left out (DG66)'),
 ('no furniture in the list', PAGE, 'list: Gen.HOUSE_BLOCKS.map(', 'list: [].map(', 'list', 'are in the block list'),
 ('Lullaby plays Tea room', PAGE, "2: ['static/music/lullaby.ogg.bin']", '2: []', 'music', 'Lullaby'),
 ('the host never hears of the switch', PAGE, "if (welcome) post('pet-switched', { on: on });", '', 'pat', 'the host hears'),
 ('an unreadable sheet is believed', PAGE, 'if (!pet.atlas) return;', "if (!pet.atlas) pet.atlas = { px: new Uint8Array(65536), w: 14, h: 13 };", 'odd', 'the tea room, no pet'),
 ('the pause at opening', WEB, 'else if (was) ovIdleAt = Game.Time; }', 'else ovIdleAt = Game.Time; }', 'start', 'with no pause'),
 ('Walk in jumps', WEB, '#define GLIDE_SECS 3.2f', '#define GLIDE_SECS 0.01f', 'start', 'a glide, not a jump'),
 ('the haze not put back', WEB, 'ovView   = Game_UserViewDistance;', 'ovView   = 512;', 'start', 'the clouds and the view distance'),
 ('facing the old way in a saved home', 'src/Formats.c', 'Math_Deg2Packed(p->Base.Yaw)', 'Math_Deg2Packed(p->SpawnYaw)', 'home', 'facing the way they were'),
 ('it never pops back', PET, 'if (pet.gone > 0.7f)', 'if (false)', 'pet', 'pops back beside you (DG3)'),
 ('it finds no door', PET, 'gY[c], PET_UP, back ? PET_UP : PET_DOWN, wade, &y, NULL) &&', 'gY[c], back ? PET_DOWN : PET_UP, back ? PET_UP : PET_DOWN, wade, &y, NULL) &&', 'pet', 'by the door'),
 ('trapped for good', PET, 'int i, k; float x, z, t; cc_bool w;\n\tfor (k = 0; k < 5', 'int i, k; float x, z, t; cc_bool w;\n\tif (petPlaced) return false;\n\tfor (k = 0; k < 5', 'pet', 'walled in'),
 ('it follows you into the air', PET, 'high = at.y - y > 1.5f && !wet;', 'high = false;', 'pet', 'while you fly'),
 ('it sinks', PET, 'if (Watery(b)) {\n\t\t\tif (!wade) return false;', 'if (Watery(b)) { continue;\n\t\t\tif (!wade) return false;', 'pet', 'it floats'),
 ('a click goes through it', PET, 'if (meets && fresh) { petHeld = true; Pat(); }\n\treturn meets;', 'if (meets && fresh) Pat();\n\treturn false;', 'pat', 'the block behind safe'),
 ('the button held digs on', PET, 'if (petHeld) return true;', 'if (petHeld) return false;', 'pat', 'the button kept down'),
 ('patted through a wall', PET, '< along) return false; }\n\treturn true;', '< along) return true; }\n\treturn true;', 'pat', 'through a wall there is no pat'),
 ('a tap counts in the middle only', PET, 'if (!RayMeetsPet(d)) return false;\n\tPat(); return true;', 'return false;', 'pat', 'a quick tap'),
 ('the picture hangs on air', PET, 'if (!frameOn || !framed.px || !World.Loaded) return false;', 'return frameOn;', 'home', 'the picture goes'),
]
bad = 0; os.makedirs(WORK, exist_ok=True)
for name, f, a, b, part, words in B:
    if only not in name: continue
    if f != PAGE and not cc: continue
    copy = os.path.join(WORK, 'tile'); shutil.rmtree(copy, ignore_errors=True); shutil.copytree(TILE, copy)
    path = os.path.join(copy, f) if f == PAGE else os.path.join(cc, f); raw = open(path, 'rb').read(); crlf = b'\r\n' in raw
    text = raw.decode('latin-1').replace('\r\n', '\n')
    if text.count(a) < 1: print('NOT FOUND -', name); bad += 1; continue
    new = text.replace(a, b, 1); open(path, 'wb').write((new.replace('\n', '\r\n') if crlf else new).encode('latin-1'))
    try:
        if f != PAGE:
            r = subprocess.run(['make', '-f', 'misc/makefiles/webtile-dango.mk', 'RELEASE=1', '-j2'], cwd=cc, capture_output=True, text=True)
            if r.returncode: print('DID NOT BUILD -', name, [l for l in (r.stdout + r.stderr).split('\n') if 'error' in l][:2]); bad += 1; continue
            shutil.copyfile(os.path.join(cc, 'ClassiCube-dango.js'), os.path.join(copy, 'ClassiCube.js'))
            open(os.path.join(copy, 'static/ClassiCube.wasm.bin'), 'wb').write(b'TBLOCKS1' + open(os.path.join(cc, 'ClassiCube-dango.wasm'), 'rb').read())
        out = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'check_dango.py'), copy, EXPECTED, os.path.join(WORK, 'p'), part], capture_output=True, text=True, env=os.environ).stdout
    finally:
        if f != PAGE: open(path, 'wb').write(raw)
    failed = [l[5:] for l in out.split('\n') if l.startswith('FAIL ')]; hit = any(words in l for l in failed)
    if not hit: bad += 1
    print('caught -' if hit else 'MISSED -', name, '' if hit else f'({len(failed)} other failures: {failed[:2]})', flush=True)
if cc: subprocess.run(['make', '-f', 'misc/makefiles/webtile-dango.mk', 'RELEASE=1', '-j2'], cwd=cc, capture_output=True)
sys.exit(1 if bad else 0)
