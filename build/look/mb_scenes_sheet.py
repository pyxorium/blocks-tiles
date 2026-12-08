"""Mandala Blocks, stage 2: rolled worlds in the game, Storybook beside Mandala, at real size (960 x 540).
Usage: python3 mb_scenes_sheet.py STORYBOOK_SHOTS MANDALA_SHOTS OUT.png "TITLE" "NOTE" name="caption" ...
(the shots from mb_shots.py, the same job names in both folders)"""
import sys
from PIL import Image, ImageDraw, ImageFont
SB, MA, OUT, TITLE, NOTE = sys.argv[1:6]
ROWS = [a.split('=', 1) for a in sys.argv[6:]]
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
fh, fb, f = ImageFont.truetype(FB, 26), ImageFont.truetype(FB, 17), ImageFont.truetype(F, 15)
P = 20; W = 960 * 2 + P * 3; RH = 540 + 62
im = Image.new('RGB', (W, 110 + len(ROWS) * RH), (246, 243, 236)); d = ImageDraw.Draw(im)
d.text((P, 18), TITLE, font=fh, fill=(30, 30, 30))
d.text((P, 56), NOTE, font=f, fill=(70, 70, 70))
y = 100
for k, cap in ROWS:
    d.text((P, y + 10), cap, font=fb, fill=(30, 30, 30))
    for i, (lab, folder) in enumerate((('Storybook', SB), ('Mandala', MA))):
        d.text((P + i * (960 + P), y + 34), lab, font=f, fill=(90, 90, 90))
        im.paste(Image.open(f'{folder}/{k}.png').convert('RGB'), (P + i * (960 + P), y + 56))
    y += RH
im.save(OUT, optimize=True); print('wrote', OUT, im.size)
