"""Thunderbird Blocks, Mandala Blocks and Dango Blocks: assembles a tile folder (only what gets published) from the build outputs.

Usage: python3 make_tile.py OUT_DIR --cc CLASSICUBE_DIR --pack PACK_DIR [--winter WINTER_PACK_DIR] --world SORIA_MORIA.cw
                            --page PAGE_DIR [--music MUSIC_DIR] [--sounds SOUNDS_DIR] [--card CARD.png] [--icon ICON.png]
                            [--builders BUILDERS_DIR]
  Mandala Blocks (stage 3): add --tile mandala --game ClassiCube-roll --mandala-pack MANDALA_PACK_DIR
                            --generator ../mandala/mandala.js, with --page page-mandala and no --world
  Dango Blocks (stage 3): add --tile dango --game ClassiCube-dango --dango-packs DIR --mandala-pack MANDALA_PACK_DIR
                            --generator ../dango/dango.js, with --page page-dango, --music: the three tunes (dango_music.py's output, or
                            ../tiles/dango/static/music, the approved ones), no --world
  CLASSICUBE_DIR  the patched ClassiCube checkout after `make -f misc/makefiles/webtile.mk RELEASE=1`
  PACK_DIR        make_pack.py's output for Storybook (default.zip); shipped as static/packs/storybook.zip.bin
  WINTER_PACK_DIR make_pack.py's output for Winter (round 8); shipped as static/packs/winter.zip.bin
  PAGE_DIR        index.html and tile-host.js
  MUSIC_DIR       make_music.py --round 2's output: folk-1.ogg ... ambient-3.ogg (each shipped labelled, as
                  static/music/<id>.ogg.bin: an Ogg file starts "OggS", which a PDS would sniff)
  SOUNDS_DIR      make_sounds.py's output: the 59 step_/dig_ WAV files, shipped together as static/sounds.bin:
                  the label, a 4-byte length, a JSON index { name: [offset, length] }, then the files
  BUILDERS_DIR    make_pack.py --builders' output: builder-1.png to builder-6.png (building together, stage 2),
                  shipped together as static/builders.bin, in the sounds file's shape (a PNG in a tile fails
                  appmosphe.re's Publish, and a PDS would sniff it)
  --tile          thunderbird (the default) or mandala: the manifest's name and words, and the art licence's
  --game          the game's file names in CLASSICUBE_DIR (default ClassiCube: ClassiCube.js, ClassiCube.wasm;
                  Mandala Blocks: ClassiCube-roll, from misc/makefiles/webtile-roll.mk); shipped as ClassiCube.js
  MANDALA_PACK_DIR make_pack.py's output for the Mandala pack; shipped as static/packs/mandala.zip.bin (Thunderbird
                  Blocks too since version 9: every blocks tile carries every pack, MT6)
  --dango-packs   a folder with make_pack.py's output for each of the eight Dango colours: DIR/dango-dango/default.zip,
                  DIR/dango-lavender/default.zip ...; shipped as static/packs/dango-<colour>.zip.bin
  --generator     mandala/mandala.js, shipped as mandala-gen.js: the same text made a plain script (each
                  "export " taken off the start of its line, wrapped so it sets window.MandalaGen), because a
                  tile's frame may refuse a module's request (modules are fetched with CORS)
  CARD.png        the card picture (16:9); wrapped in screenshot.svg (an SVG holding the picture),
                  because appmosphe.re's Publish fails on PNG files
The three binary files get an 8-byte label in front ("TBLOCKS1"), stripped by the page, so a PDS
that sniffs uploads doesn't take them for wasm, zip or gzip (the pine's finding).
"""
import sys, os, json, shutil, base64, argparse, io

LABEL = b'TBLOCKS1'
ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--cc', required=True); ap.add_argument('--pack', required=True)
ap.add_argument('--winter'); ap.add_argument('--world'); ap.add_argument('--page', required=True)
ap.add_argument('--tile', default='thunderbird', choices=['thunderbird', 'mandala', 'dango'])
ap.add_argument('--game', default='ClassiCube'); ap.add_argument('--mandala-pack'); ap.add_argument('--dango-packs'); ap.add_argument('--generator')
ap.add_argument('--card'); ap.add_argument('--icon')
ap.add_argument('--music'); ap.add_argument('--sounds'); ap.add_argument('--builders')
a = ap.parse_args()
MANDALA = a.tile == 'mandala'
DANGO = a.tile == 'dango'
if a.tile == 'thunderbird' and not a.world: ap.error('--world is needed for Thunderbird Blocks')
if DANGO and not (a.dango_packs and a.generator): ap.error('Dango Blocks needs --dango-packs and --generator')
if MANDALA and not (a.mandala_pack and a.generator): ap.error('Mandala Blocks needs --mandala-pack and --generator')

OUT = a.out
if os.path.exists(OUT): shutil.rmtree(OUT)
os.makedirs(os.path.join(OUT, 'static'))

def copy(src, rel): shutil.copyfile(src, os.path.join(OUT, rel))
def labelled(src, rel):
    with open(src, 'rb') as f: data = f.read()
    with open(os.path.join(OUT, rel), 'wb') as f: f.write(LABEL + data)

copy(os.path.join(a.page, 'index.html'), 'index.html')
copy(os.path.join(a.page, 'tile-host.js'), 'tile-host.js')
copy(os.path.join(a.cc, a.game + '.js'), 'ClassiCube.js')
labelled(os.path.join(a.cc, a.game + '.wasm'), 'static/ClassiCube.wasm.bin')
os.makedirs(os.path.join(OUT, 'static', 'packs'))
if a.mandala_pack: labelled(os.path.join(a.mandala_pack, 'default.zip'), 'static/packs/mandala.zip.bin')   # Thunderbird Blocks too since version 9 (MT6)
if DANGO:
    for c in ('dango', 'lavender', 'mint', 'peach', 'sky', 'butter', 'rose', 'ink'):
        labelled(os.path.join(a.dango_packs, 'dango-' + c, 'default.zip'), f'static/packs/dango-{c}.zip.bin')
labelled(os.path.join(a.pack, 'default.zip'), 'static/packs/storybook.zip.bin')
if a.winter: labelled(os.path.join(a.winter, 'default.zip'), 'static/packs/winter.zip.bin')
if a.world: labelled(a.world, 'static/soria-moria.cw.bin')
if MANDALA or DANGO:
    import re
    with open(a.generator, encoding='utf-8') as f: src = f.read()
    names = re.findall(r'^export (?:const|function) (\w+)', src, flags=re.M)
    body = re.sub(r'^export (const|function) ', r'\1 ', src, flags=re.M)
    word = 'dango' if DANGO else 'mandala'
    with open(os.path.join(OUT, word + '-gen.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(f'// {word.capitalize()} Blocks: the world generator, {word}/{word}.js made a plain script by make_tile.py (each\n'
                '// "export " taken off; nothing else changed). Sets window.MandalaGen.\n'
                "(function () {\n'use strict';\n" + body +
                f'\nwindow.{word.capitalize()}Gen = {{ ' + ', '.join(names) + ' };\n})();\n')
if a.music:
    os.makedirs(os.path.join(OUT, 'static', 'music'))
    if DANGO:
        for n in ('little-hops', 'lullaby', 'tea-room'):   # dango_music.py's .ogg, or the labelled files of a tile already made
            src = os.path.join(a.music, n + '.ogg')
            if os.path.exists(src): labelled(src, f'static/music/{n}.ogg.bin')
            else: copy(src + '.bin', f'static/music/{n}.ogg.bin')
    else:
      for kind in ('folk', 'ambient'):
        for i in (1, 2, 3):
            labelled(os.path.join(a.music, f'{kind}-{i}.ogg'), f'static/music/{kind}-{i}.ogg.bin')
if a.sounds:
    import struct
    names = sorted(n for n in os.listdir(a.sounds) if n.endswith('.wav'))
    index, blobs, at = {}, [], 0
    for n in names:
        with open(os.path.join(a.sounds, n), 'rb') as f: b = f.read()
        index[n[:-4]] = [at, len(b)]; blobs.append(b); at += len(b)
    head = json.dumps(index, separators=(',', ':'), sort_keys=True).encode()
    with open(os.path.join(OUT, 'static', 'sounds.bin'), 'wb') as f:
        f.write(LABEL + struct.pack('<I', len(head)) + head + b''.join(blobs))
def bundle(folder, names, rel):
    import struct
    index, blobs, at = {}, [], 0
    for n in names:
        with open(os.path.join(folder, n), 'rb') as f: b = f.read()
        index[os.path.splitext(n)[0]] = [at, len(b)]; blobs.append(b); at += len(b)
    head = json.dumps(index, separators=(',', ':'), sort_keys=True).encode()
    with open(os.path.join(OUT, rel), 'wb') as f:
        f.write(LABEL + struct.pack('<I', len(head)) + head + b''.join(blobs))
if a.builders:
    bundle(a.builders, ['builder-%d.png' % i for i in range(1, 7)], 'static/builders.bin')
copy(os.path.join(a.cc, 'license.txt'), 'LICENSE-ClassiCube.txt')
with open(os.path.join(OUT, 'ART-LICENSE.txt'), 'w') as f:
  if DANGO:
    f.write('Dango Blocks: the Dango texture pack in its eight colours, the Storybook, Winter and Mandala packs,\n'
            'the worlds the generator rolls, their houses and furniture, the dango picture, the music (three\n'
            'tunes) and the footsteps and block sounds, by Thunderbird Cafe, all generated from code for this\n'
            'tile (no samples). Dedicated to the public domain under CC0 1.0:\n'
            'https://creativecommons.org/publicdomain/zero/1.0/\n\n'
            'Not ours, and not in this tile: a player\'s own Atmochi pet and the picture of its room, which the\n'
            'page around the tile may hand over while they play. They are Atmochi\'s art (https://atmochi.pet).\n')
  elif MANDALA:
    f.write('Mandala Blocks: the Mandala, Storybook and Winter texture packs, the worlds the\n'
            'generator rolls, the music (six pieces, folk and ambient) and the footsteps and block sounds,\n'
            'by Thunderbird Cafe, all generated from code for this tile (no samples).\n'
            'Dedicated to the public domain under CC0 1.0:\n'
            'https://creativecommons.org/publicdomain/zero/1.0/\n\n'
            'The worlds are inspired by the symmetric designs of many cultures: mandalas, geometric gardens,\n'
            'rose windows, star forts. They claim to be none of them.\n')
  else:
    f.write('Thunderbird Blocks: the Storybook and Winter texture packs, the Soria Moria world, the music\n'
            '(six pieces, folk and ambient) and the footsteps and block sounds,\n'
            'by Thunderbird Cafe, all generated from code for this tile (no samples).\n'
            'Dedicated to the public domain under CC0 1.0:\n'
            'https://creativecommons.org/publicdomain/zero/1.0/\n\n'
            'The Soria Moria view is inspired by Theodor Kittelsen\'s painting\n'
            '"Far, far away he saw something bright and glittering" (1900, public domain).\n')

def svg_wrap(png_path, w, h):
    from PIL import Image
    im = Image.open(png_path).convert('RGB')
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=88, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            f'<image width="{w}" height="{h}" href="data:image/jpeg;base64,{b64}"/></svg>\n')

icons, shots = [], []
if a.card:
    from PIL import Image
    cw, ch = Image.open(a.card).size
    with open(os.path.join(OUT, 'screenshot.svg'), 'w') as f: f.write(svg_wrap(a.card, cw, ch))
    shots = [{'src': '/screenshot.svg', 'sizes': f'{cw}x{ch}', 'type': 'image/svg+xml'}]
if a.icon:
    with open(os.path.join(OUT, 'icon.svg'), 'w') as f: f.write(svg_wrap(a.icon, 256, 256))
    icons = [{'src': '/icon.svg', 'sizes': '256x256', 'type': 'image/svg+xml'}]

# The page's own policy (Robin's required policy is added by his hosts on top; the stricter wins).
CSP = ("default-src 'self' blob: data:; script-src 'self' 'wasm-unsafe-eval'; script-src-attr 'none'; "
       "style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self'; "
       "worker-src 'none'; form-action 'none'; manifest-src 'none'; object-src 'none'; base-uri 'none';")
TYPES = {'.html': 'text/html', '.js': 'text/javascript', '.txt': 'text/plain', '.svg': 'image/svg+xml',
         '.bin': 'application/octet-stream'}
resources = {}
for root, _, names in os.walk(OUT):
    for n in sorted(names):
        rel = '/' + os.path.relpath(os.path.join(root, n), OUT).replace(os.sep, '/')
        if rel == '/index.html':
            resources['/'] = {'content-type': 'text/html', 'content-security-policy': CSP}
        else:
            resources[rel] = {'content-type': TYPES[os.path.splitext(n)[1]]}
manifest = {
    'name': 'Dango Blocks',
    'short_name': 'Dango Blocks',
    # stage 3's words; to be made final when it is published
    'description': ('A small cosy block world with a little house to furnish, made with the open-source ClassiCube engine '
                    '(an independent project, not affiliated with or endorsed by ClassiCube). Opened in Raku with an Atmochi '
                    'pet, the world is rolled from your pet, and it comes along as you build.'),
    'categories': ['games'],
    'sizing': {'width': 960, 'height': 540, 'minWidth': 480, 'minHeight': 270},
    'icons': icons,
    'screenshots': shots,
    'resources': dict(sorted(resources.items(), key=lambda kv: (kv[0] != '/', kv[0]))),
} if DANGO else {
    'name': 'Mandala Blocks',
    'short_name': 'Mandala Blocks',
    # stage 5 (owner, Dec 9): the engine named as the engine, not as the game
    'description': ('A calm block game made with the open-source ClassiCube engine. Worlds are rolled from a recipe, '
                    'symmetric around a centre, and seen from above before you walk in. Save your worlds through Raku.'),
    'categories': ['games'],
    'sizing': {'width': 960, 'height': 540, 'minWidth': 480, 'minHeight': 270},
    'icons': icons,
    'screenshots': shots,
    'resources': dict(sorted(resources.items(), key=lambda kv: (kv[0] != '/', kv[0]))),
} if MANDALA else {
    'name': 'Thunderbird Blocks',
    'short_name': 'Tbird Blocks',
    'description': ('A little block-building world to wander and build in. You start on a dark hill; '
                    'far, far away on the last ridge, something gold is glittering. '
                    'Built on ClassiCube by UnknownShadow200 (BSD licence; an independent project, not affiliated with or endorsed by ClassiCube). '
                    'Art, world, music and sounds CC0.'),
    'categories': ['games'],
    'sizing': {'width': 960, 'height': 540, 'minWidth': 480, 'minHeight': 270},
    'icons': icons,
    'screenshots': shots,
    'resources': dict(sorted(resources.items(), key=lambda kv: (kv[0] != '/', kv[0]))),
}
with open(os.path.join(OUT, 'manifest.json'), 'w') as f: json.dump(manifest, f, indent=2); f.write('\n')
total = 0
for k in manifest['resources']:
    p = os.path.join(OUT, 'index.html' if k == '/' else k.lstrip('/')); s = os.path.getsize(p); total += s
    print(f'{s:>10,}  {k}')
print(f'{total:>10,}  total in {len(manifest["resources"])} files')
