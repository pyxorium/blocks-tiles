"""Dango Blocks, stage 2: the picture sheets, from shots.py's and topview.mjs's pictures.
Usage: python3 sheets.py PICTURES_DIR OUT.png "TITLE" "NOTE" COLUMNS CELL_WIDTH name="Caption" ...   (a name is a PNG in PICTURES_DIR)"""
import glob, sys
from PIL import Image, ImageDraw, ImageFont
SRC, OUT, TITLE, NOTE, COLS, CW = sys.argv[1:7]; COLS, CW = int(COLS), int(CW); ITEMS = [a.split('=', 1) for a in sys.argv[7:]]
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'
ft, fc, fn = ImageFont.truetype(F % '-Bold', 30), ImageFont.truetype(F % '-Bold', 18), ImageFont.truetype(F % '', 17)
M, GAP, CAP = 36, 24, 34; ink = (63, 52, 112)
pics = [(Image.open(f'{SRC}/{n}.png').convert('RGB'), c) for n, c in ITEMS]
pics = [(p.resize((CW, round(p.height * CW / p.width)), Image.NEAREST if p.width <= CW else Image.LANCZOS), c) for p, c in pics]
rows = [pics[i:i + COLS] for i in range(0, len(pics), COLS)]
hs = [max(p.height for p, _ in r) + CAP + GAP for r in rows]
im = Image.new('RGB', (2 * M + COLS * CW + (COLS - 1) * GAP, 122 + sum(hs) + M - GAP), (247, 244, 253)); d = ImageDraw.Draw(im)
d.text((M, 28), TITLE, font=ft, fill=ink); d.text((M, 72), NOTE, font=fn, fill=(98, 88, 140)); y = 116
for r, h in zip(rows, hs):
    for i, (p, c) in enumerate(r):
        x = M + i * (CW + GAP); d.text((x, y), c, font=fc, fill=ink); im.paste(p, (x, y + CAP - 6))
    y += h
im.save(OUT); print(OUT, im.size)
