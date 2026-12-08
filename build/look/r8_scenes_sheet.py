"""Round 8 look rounds: Soria Moria in Fancy lighting, Storybook beside Winter, at real size.
Usage: python3 r8_scenes_sheet.py SHOTS_DIR OUT.png "TITLE"   (the shots from r8_shots.py)"""
import sys
from PIL import Image, ImageDraw, ImageFont
SHOTS, OUT, TITLE = sys.argv[1], sys.argv[2], sys.argv[3]
F = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
fh, fb, f = ImageFont.truetype(FB, 26), ImageFont.truetype(FB, 17), ImageFont.truetype(F, 15)
rows = [('start', 'The start view (Soria Moria unchanged: only the blocks change)'),
        ('gates', 'Three gateways in gold: thin pane, half-thick, full cube (left to right); a light beside each'),
        ('gate-thin', 'Thin pane (2 of 16 deep): sits back in the frame (chosen, look round 1)'),
        ('gate-half', 'Half-thick pane (8 of 16 deep)'),
        ('gate-full', 'Full cube: flush with the frame'),
        ('room', 'A closed stone-brick room: the light on the floor (warm), a thin-pane gateway on the far wall (soft white glow)')]
P = 20; W = 960 * 2 + P * 3; RH = 540 + 54
im = Image.new('RGB', (W, 110 + len(rows) * RH), (246, 243, 236)); d = ImageDraw.Draw(im)
d.text((P, 18), TITLE, font=fh, fill=(30, 30, 30))
d.text((P, 56), "Real size (960 x 540, the tile's preferred size), interface hidden. Test copies of version 5 with the new "
       "blocks added to the world by hand; nothing here is the finished game.", font=f, fill=(70, 70, 70))
y = 100
for k, cap in rows:
    d.text((P, y + 10), cap, font=fb, fill=(30, 30, 30))
    for i, pk in enumerate(['storybook', 'winter']):
        d.text((P + i * (960 + P), y + 32), pk.capitalize(), font=f, fill=(90, 90, 90))
        im.paste(Image.open(f'{SHOTS}/{pk}-{k}.png').convert('RGB'), (P + i * (960 + P), y + 52))
    y += RH
im.save(OUT, optimize=True); print('wrote', OUT, im.size)
