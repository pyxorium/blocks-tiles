"""Round 8 look round 2: every block, Storybook beside Winter, at real size and enlarged (x5); then the menus and
the Builder. Usage: python3 r8_sheet.py STORYBOOK_DIR WINTER_DIR OUT.png"""
import sys, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

SB, WI, OUT = sys.argv[1:4]
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
font, fontb, fonth, fonts = ImageFont.truetype(F, 15), ImageFont.truetype(FB, 15), ImageFont.truetype(FB, 26), ImageFont.truetype(F, 13)
rows = json.load(open(os.path.join(os.path.dirname(__file__), 'blocks.json')))
blocks = []
for name, top, side, bot, h in rows:
    if name in ('Air', 'Still water', 'Still lava'): continue
    faces = []
    for lab, t in (('top', int(top)), ('side', int(side)), ('bottom', int(bot))):
        if t not in [f[1] for f in faces]: faces.append((lab, t))
    blocks.append((name, faces))
blocks.append(('NEW: Torch (Storybook) / Lantern (Winter)', [('sprite', 96)]))
blocks.append(('NEW: Portal pane', [('face', 97), ('edge', 98)]))

atl = {k: Image.open(os.path.join(d, 'terrain.png')).convert('RGBA') for k, d in (('sb', SB), ('wi', WI))}
def tile(k, n): return atl[k].crop((n % 16 * 16, n // 16 * 16, n % 16 * 16 + 16, n // 16 * 16 + 16))
BG = (150, 168, 190, 255)        # a soft sky grey-blue behind see-through blocks and sprites
def on_bg(im):
    b = Image.new('RGBA', im.size, BG); b.alpha_composite(im); return b

Z, PAD = 5, 10
CELL_W, CELL_H, COLS = 900, 150, 2
n_rows = (len(blocks) + COLS - 1) // COLS
TOP = 110
H_BLOCKS = TOP + n_rows * CELL_H
sheet = Image.new('RGBA', (COLS * CELL_W + 2 * PAD, H_BLOCKS + 560), (246, 243, 236, 255))
d = ImageDraw.Draw(sheet)
d.text((PAD + 8, 18), 'Thunderbird Blocks, round 8, look round 2: every block, Storybook beside Winter', font=fonth, fill=(30, 30, 30))
d.text((PAD + 8, 56), 'Each face at real size (16 px), then enlarged five times. A red dot: changed in Winter. '
       'See-through blocks and sprites are shown on a soft blue-grey.', font=font, fill=(70, 70, 70))
for i, (name, faces) in enumerate(blocks):
    cx = PAD + (i % COLS) * CELL_W; cy = TOP + (i // COLS) * CELL_H
    d.rectangle((cx + 4, cy + 2, cx + CELL_W - 6, cy + CELL_H - 6), fill=(255, 255, 255), outline=(222, 216, 204))
    changed = any(np.array(tile('sb', t)).tobytes() != np.array(tile('wi', t)).tobytes() for _, t in faces)
    d.text((cx + 14, cy + 8), name, font=fontb, fill=(30, 30, 30))
    if changed: d.ellipse((cx + CELL_W - 26, cy + 10, cx + CELL_W - 16, cy + 20), fill=(200, 50, 50))
    x = cx + 14
    for k, lab in (('sb', 'Storybook'), ('wi', 'Winter')):
        d.text((x, cy + 30), lab, font=fonts, fill=(90, 90, 90))
        xx = x
        for fl, t in faces:
            sheet.alpha_composite(on_bg(tile(k, t)), (xx, cy + 50))
            xx += 20
        xx += 6
        for fl, t in faces:
            sheet.alpha_composite(on_bg(tile(k, t)).resize((16 * Z, 16 * Z), Image.NEAREST), (xx, cy + 48))
            if len(faces) > 1: d.text((xx, cy + 48 + 16 * Z - 1), fl, font=fonts, fill=(120, 120, 120))
            xx += 16 * Z + 4
        x = cx + 14 + (CELL_W - 20) // 2
    d.line((cx + (CELL_W) // 2 + 2, cy + 30, cx + (CELL_W) // 2 + 2, cy + CELL_H - 14), fill=(230, 226, 218))

# menus and the Builder
y = H_BLOCKS + 20
d.text((PAD + 8, y), 'Menus, hotbar and the Builder', font=fonth, fill=(30, 30, 30))
y += 44
x = PAD + 14
for k, dd, lab in (('sb', SB, 'Storybook'), ('wi', WI, 'Winter')):
    d.text((x, y), lab, font=fontb, fill=(30, 30, 30))
    gui = Image.open(os.path.join(dd, 'gui.png')).convert('RGBA').crop((0, 0, 200, 106))
    sheet.alpha_composite(on_bg(gui).resize((400, 212), Image.NEAREST), (x, y + 26))
    ch = Image.open(os.path.join(dd, 'char.png')).convert('RGBA')
    # the Builder's front: head 8,8 (8x8), body 20,20 (8x12), arms 44,20 (4x12), legs 4,20 (4x12)
    fig = Image.new('RGBA', (16, 32), (0, 0, 0, 0))
    fig.alpha_composite(ch.crop((8, 8, 16, 16)), (4, 0)); fig.alpha_composite(ch.crop((20, 20, 28, 32)), (4, 8))
    fig.alpha_composite(ch.crop((44, 20, 48, 32)), (0, 8)); fig.alpha_composite(ch.crop((44, 20, 48, 32)).transpose(Image.FLIP_LEFT_RIGHT), (12, 8))
    fig.alpha_composite(ch.crop((4, 20, 8, 32)), (4, 20)); fig.alpha_composite(ch.crop((4, 20, 8, 32)).transpose(Image.FLIP_LEFT_RIGHT), (8, 20))
    sheet.alpha_composite(on_bg(fig).resize((16 * 12, 32 * 12), Image.NEAREST), (x + 420, y + 26))
    x += 700
sheet.convert('RGB').save(OUT, optimize=True)
print('wrote', OUT, sheet.size)
