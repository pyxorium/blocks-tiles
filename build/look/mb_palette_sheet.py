"""Mandala Blocks, stage 2 (the Mandala pack): the blocks each palette uses, Storybook beside Mandala.
Usage: python3 mb_palette_sheet.py STORYBOOK_DIR MANDALA_DIR PALETTE_BLOCKS.json OUT.png "TITLE"
PALETTE_BLOCKS.json: { palette: { all: {id: count}, top: {id: count} } } (counted from rolled worlds).
For each palette: a patchwork of the blocks seen from above (each top face as a 2 x 2 patch, lit by the palette's
sunlight on its fog colour, at real size and doubled), then every block it uses, each face at real size and x4."""
import sys, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SB, MA, PB, OUT = sys.argv[1:5]
TITLE = sys.argv[5] if len(sys.argv) > 5 else 'Mandala pack: the blocks each palette uses'
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
font, fontb, fonth, fonts = (ImageFont.truetype(F, 15), ImageFont.truetype(FB, 15),
                             ImageFont.truetype(FB, 26), ImageFont.truetype(F, 13))
fontp = ImageFont.truetype(FB, 21)
ROWS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blocks.json')))
PAL = json.load(open(PB))
ENV = {  # the palettes' env colours, as mandala.js writes them into the world
    'desert': ('Desert stone', '#9cc8e8', '#f3e2bd', '#fff3dc', '#9a8466'),
    'jade': ('Jade', '#9fd4c4', '#dcefe4', '#f2fff6', '#5d7d70'),
    'snow': ('Snow', '#b8cde6', '#eef3f9', '#ffffff', '#8c98ad'),
    'sunset': ('Sunset', '#e7907a', '#f7c59a', '#ffd6ad', '#7c5a72'),
}

def faces(bid):
    if bid == 80: return 'Waterfall (80)', [('all faces: water\'s picture', 14)]
    name, top, side, bot, h = ROWS[bid]
    out = []
    for lab, t in (('top', int(top)), ('side', int(side)), ('bottom', int(bot))):
        if t not in [f[1] for f in out]: out.append((lab, t))
    return name, out

atl = {k: Image.open(os.path.join(d, 'terrain.png')).convert('RGBA') for k, d in (('sb', SB), ('ma', MA))}
def tile(k, n): return atl[k].crop((n % 16 * 16, n // 16 * 16, n % 16 * 16 + 16, n // 16 * 16 + 16))
BG = (150, 168, 190, 255)
def on(im, bg=BG):
    b = Image.new('RGBA', im.size, bg); b.alpha_composite(im); return b
def hexrgb(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def lit(im, sun):
    a = np.array(im).astype(np.float64); a[..., :3] *= np.array(hexrgb(sun)) / 255.0
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')

Z = 4
CELL_W, CELL_H, COLS, PAD = 610, 128, 3, 12
W = COLS * CELL_W + 2 * PAD
parts = []   # (height, draw function)

def block_list(p):
    top = [int(k) for k, _ in sorted(PAL[p]['top'].items(), key=lambda e: -e[1])]
    rest = [int(k) for k in PAL[p]['all'] if int(k) not in top]
    return [b for b in top + sorted(rest) if b not in (0, 7)]

sections = []
for p in ('desert', 'jade', 'snow', 'sunset'):
    bl = block_list(p)
    tops = [b for b in bl if str(b) in PAL[p]['top']]
    n_rows = (len(bl) + COLS - 1) // COLS
    sections.append((p, bl, tops, 60 + 2 * (40 + 12 + 80 + 20) + 30 + n_rows * CELL_H + 30))

H = 110 + sum(s[3] for s in sections)
sheet = Image.new('RGBA', (W, H), (246, 243, 236, 255))
d = ImageDraw.Draw(sheet)
d.text((PAD + 8, 18), TITLE, font=fonth, fill=(30, 30, 30))
d.text((PAD + 8, 56), 'For each palette: the blocks seen from above, side by side (each top face as a 2 x 2 patch, lit by the '
       'palette\'s sunlight, at real size and doubled), then every block it uses, each face at real size and x4. '
       'Storybook left, Mandala right.', font=font, fill=(70, 70, 70))
d.text((PAD + 8, 78), 'A red dot: the Mandala pack draws it differently. Sprites and see-through blocks on a soft blue-grey.',
       font=font, fill=(70, 70, 70))
y = 110
for p, bl, tops, h in sections:
    name, sky, fog, sun, amb = ENV[p]
    d.rectangle((PAD, y, W - PAD, y + 3), fill=(200, 190, 175))
    d.text((PAD + 8, y + 14), name, font=fontp, fill=(30, 30, 30))
    x = PAD + 260
    for lab, c in (('sky', sky), ('fog', fog), ('sunlight', sun), ('shadow', amb)):
        d.rectangle((x, y + 16, x + 22, y + 38), fill=hexrgb(c), outline=(120, 120, 120)); d.text((x + 28, y + 19), lab, font=fonts, fill=(80, 80, 80)); x += 110
    y += 60
    for k, lab in (('sb', 'Storybook'), ('ma', 'Mandala')):
        d.text((PAD + 8, y + 6), lab, font=fontb, fill=(30, 30, 30))
        strip = Image.new('RGBA', (len(tops) * 32 + 4 * (len(tops) + 1), 40), hexrgb(fog) + (255,))
        for i, b in enumerate(tops):
            t = faces(b)[1][0][1]; tl = lit(on(tile(k, t), hexrgb(fog) + (255,)), sun)
            patch = Image.new('RGBA', (32, 32))
            for dx in (0, 16):
                for dy in (0, 16): patch.alpha_composite(tl, (dx, dy))
            strip.alpha_composite(patch, (4 + i * 36, 4))
        sheet.alpha_composite(strip, (PAD + 110, y))
        sheet.alpha_composite(strip.resize((strip.width * 2, strip.height * 2), Image.NEAREST), (PAD + 110, y + 52))
        y += 40 + 12 + 80 + 20
    y += 30
    for i, b in enumerate(bl):
        cx = PAD + (i % COLS) * CELL_W; cy = y + (i // COLS) * CELL_H
        nm, fs = faces(b)
        d.rectangle((cx + 4, cy + 2, cx + CELL_W - 6, cy + CELL_H - 6), fill=(255, 255, 255), outline=(222, 216, 204))
        changed = any(np.array(tile('sb', t)).tobytes() != np.array(tile('ma', t)).tobytes() for _, t in fs)
        d.text((cx + 14, cy + 7), '%s (%d)' % (nm, b) if b != 80 else nm, font=fontb, fill=(30, 30, 30))
        if changed: d.ellipse((cx + CELL_W - 26, cy + 10, cx + CELL_W - 16, cy + 20), fill=(200, 50, 50))
        x = cx + 14
        for k in ('sb', 'ma'):
            xx = x
            for fl, t in fs:
                sheet.alpha_composite(on(tile(k, t)), (xx, cy + 34)); xx += 20
            xx += 4
            for fl, t in fs:
                sheet.alpha_composite(on(tile(k, t)).resize((16 * Z, 16 * Z), Image.NEAREST), (xx, cy + 30))
                if len(fs) > 1: d.text((xx, cy + 30 + 16 * Z), fl, font=fonts, fill=(130, 130, 130))
                xx += 16 * Z + 3
            x = cx + 14 + (CELL_W - 20) // 2
        d.line((cx + CELL_W // 2 + 2, cy + 28, cx + CELL_W // 2 + 2, cy + CELL_H - 14), fill=(230, 226, 218))
    y += ((len(bl) + COLS - 1) // COLS) * CELL_H + 30
sheet.convert('RGB').save(OUT, optimize=True)
print('wrote', OUT, sheet.size)
