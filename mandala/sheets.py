"""Mandala Blocks, stage 1: contact sheets from make_sheets.mjs's maps (and shots.py's pictures from the air).
Usage: python3 -I sheets.py MAPS_DIR OUT_DIR [SHOTS_DIR]
Writes OUT_DIR/mandala-s1-<family>.png (a row per palette; each point count with two seeds), mandala-s1-rolls.png
(six seeds of each family), mandala-s1-stairsteps.png (the same corner of 6, 8 and 12 points, enlarged) and, with
SHOTS_DIR, a sheet of in-game pictures (mandala-s1-air.png, or the file its labels.json names)."""
import sys, os, json, glob
from PIL import Image, ImageDraw, ImageFont

MAPS, OUT = sys.argv[1], sys.argv[2]
SHOTS = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(OUT, exist_ok=True)
index = {e['name']: e for e in json.load(open(os.path.join(MAPS, 'index.json')))}
FONT = '/usr/share/fonts/opentype/inter/Inter-Medium.otf'
BOLD = '/usr/share/fonts/opentype/inter/Inter-Bold.otf'
f13, f15, f22 = ImageFont.truetype(FONT, 13), ImageFont.truetype(FONT, 15), ImageFont.truetype(BOLD, 22)
INK, SOFT, PAPER = (34, 38, 46), (100, 108, 120), (246, 244, 239)
FAMS = {'terraces': ('Terraces', [4, 6, 8]), 'garden': ('Petal garden', [6, 8, 12]), 'amphitheatre': ('Amphitheatre', [6, 8, 12]),
        'starfort': ('Star fort', [4, 6, 8]), 'lotus': ('Lotus pond', [6, 8, 12]),
        'rivers': ('Rivers', [4, 6, 8])}
PALS = {'desert': 'Desert stone', 'jade': 'Jade', 'snow': 'Snow', 'sunset': 'Sunset'}
MAP = lambda f, p, pal, s: Image.open(os.path.join(MAPS, 'maps', f'{f}-{p}-{pal}-{s}.png')).convert('RGB')

def sheet(title, subtitle, cols, rows, cell, gap=14, left=110, top=96):
    w = left + cols * (cell[0] + gap) + 10
    h = top + rows * (cell[1] + 24 + gap) + 30
    im = Image.new('RGB', (w, h), PAPER); d = ImageDraw.Draw(im)
    d.text((20, 18), title, font=f22, fill=INK); d.text((20, 50), subtitle, font=f15, fill=SOFT)
    return im, d, left, top, gap

# 1. one sheet per family: a row per palette, each allowed point count with two seeds
SEEDS2 = [4417, 901]
for fam, (label, pts) in FAMS.items():
    cols = len(pts) * len(SEEDS2)
    im, d, L0, T0, g = sheet(f'{label}: every palette, {", ".join(map(str, pts))} points',
                             'Seen from straight above, one pixel per block, in the Storybook pack\'s colours. Two seeds for each point count.',
                             cols, len(PALS), (256, 256))
    for r, (pal, plabel) in enumerate(PALS.items()):
        y = T0 + r * (256 + 24 + g)
        d.text((20, y + 120), plabel, font=f15, fill=INK)
        for c, (p, s) in enumerate([(p, s) for p in pts for s in SEEDS2]):
            x = L0 + c * (256 + g)
            im.paste(MAP(fam, p, pal, s), (x, y))
            d.text((x, y + 260), f'{p} points · seed {s}', font=f13, fill=SOFT)
    im.save(os.path.join(OUT, f'mandala-s1-{fam}.png')); print('wrote', f'mandala-s1-{fam}.png', im.size)

# 2. rolls: six seeds of each family (middle point count, one palette each)
SEEDS6 = [4417, 901, 2026, 77, 1234, 555]
FAMPAL = {'terraces': 'desert', 'garden': 'jade', 'amphitheatre': 'sunset', 'starfort': 'snow', 'lotus': 'jade', 'rivers': 'jade'}
im, d, L0, T0, g = sheet('Six rolls of each family', 'The same family, points and palette; only the seed changes (sizes, rings, beds, moats, the centrepiece).',
                         6, len(FAMS), (256, 256), left=150)
for r, (fam, (label, pts)) in enumerate(FAMS.items()):
    y = T0 + r * (256 + 24 + g); p = pts[1]; pal = FAMPAL[fam]
    d.text((20, y + 110), label, font=f15, fill=INK); d.text((20, y + 132), f'{p} points · {PALS[pal]}', font=f13, fill=SOFT)
    for c, s in enumerate(SEEDS6):
        x = L0 + c * (256 + g)
        im.paste(MAP(fam, p, pal, s), (x, y)); d.text((x, y + 260), f'seed {s}', font=f13, fill=SOFT)
im.save(os.path.join(OUT, 'mandala-s1-rolls.png')); print('wrote mandala-s1-rolls.png', im.size)

# 3. stair-steps: the same corner of a world at 6, 8 and 12 points, four times bigger
ZOOM, BOX = 4, (128, 20, 236, 128)          # the north-east quarter's outer part
im, d, L0, T0, g = sheet('Stair-steps: 6 and 12 points beside 8',
                         '4 and 8 points are exact on the square grid; 6 and 12 are as close as it allows. The same corner of each world, four times bigger.',
                         3, 3, ((BOX[2] - BOX[0]) * ZOOM, (BOX[3] - BOX[1]) * ZOOM), left=150)
for r, (fam, pal) in enumerate([('garden', 'jade'), ('lotus', 'sunset'), ('amphitheatre', 'desert')]):
    y = T0 + r * ((BOX[3] - BOX[1]) * ZOOM + 24 + g)
    d.text((20, y + 200), FAMS[fam][0], font=f15, fill=INK)
    for c, p in enumerate([6, 8, 12]):
        x = L0 + c * ((BOX[2] - BOX[0]) * ZOOM + g)
        crop = MAP(fam, p, pal, 4417).crop(BOX).resize(((BOX[2] - BOX[0]) * ZOOM, (BOX[3] - BOX[1]) * ZOOM), Image.NEAREST)
        im.paste(crop, (x, y)); d.text((x, y + (BOX[3] - BOX[1]) * ZOOM + 4), f'{p} points', font=f13, fill=SOFT)
im.save(os.path.join(OUT, 'mandala-s1-stairsteps.png')); print('wrote mandala-s1-stairsteps.png', im.size)

# 4. candidates: one recipe's neighbouring seeds side by side, bigger (CANDIDATES=family,points,palette,seed,seed,...)
if os.environ.get('CANDIDATES'):
    fam, pts, pal, *seeds = os.environ['CANDIDATES'].split(',')
    Z = 2
    im, d, L0, T0, g = sheet(f'Starting world candidates: {FAMS[fam][0]} · {pts} points · {PALS[pal]}',
                             'The same recipe with neighbouring seeds, twice the size of the other sheets.', 3, (len(seeds) + 2) // 3, (256 * Z, 256 * Z), left=20)
    for i, s_ in enumerate(seeds):
        x = L0 + (i % 3) * (256 * Z + g); y = T0 + (i // 3) * (256 * Z + 24 + g)
        im.paste(MAP(fam, pts, pal, s_).resize((256 * Z, 256 * Z), Image.NEAREST), (x, y)); d.text((x, y + 256 * Z + 4), f'seed {s_}', font=f15, fill=INK)
    im.save(os.path.join(OUT, 'mandala-s1-start-candidates.png')); print('wrote mandala-s1-start-candidates.png', im.size)

# 5. in the real game (shots.py); SHOTS_DIR's labels.json may name the sheet (title, subtitle, file)
if SHOTS:
    shots = sorted(glob.glob(os.path.join(SHOTS, '*.png')))
    labels = json.load(open(os.path.join(SHOTS, 'labels.json'))) if os.path.exists(os.path.join(SHOTS, 'labels.json')) else {}
    cw, ch = 480, 270
    cols = 2; rows = (len(shots) + 1) // 2
    im, d, L0, T0, g = sheet(labels.get('_title', 'From the air, in the game'),
                             labels.get('_subtitle', 'Thunderbird Blocks version 7 with each world in place of Soria Moria: Storybook pack, Fancy lighting, the interface hidden.'),
                             cols, rows, (cw, ch), left=20)
    for i, s in enumerate(shots):
        x = L0 + (i % cols) * (cw + g); y = T0 + (i // cols) * (ch + 24 + g)
        im.paste(Image.open(s).convert('RGB').resize((cw, ch), Image.LANCZOS), (x, y))
        d.text((x, y + ch + 4), labels.get(os.path.basename(s)[:-4], os.path.basename(s)[:-4]), font=f13, fill=SOFT)
    name = labels.get('_file', 'mandala-s1-air.png')
    im.save(os.path.join(OUT, name)); print('wrote', name, im.size)
