"""Dango Blocks: the Dango pack's colours, sprites, furniture and lamp movement (make_pack.py's dango-... themes). CC0,
all our own drawing. Approved Dec 26 as mockups (claude/dango-blocks-plan.md, DG38 to DG48); moved here in stage 2.

One set of blocks for everyone; blocks(accent) recolours the special things (DG39): blossom, flowers, lamp, gateway,
bricks, and the house's wallpaper and cushions. Accents: Atmochi's seven colours in our own shades, and 'dango' (no
pet: pink, white and green).

The furniture (slots 112 to 200, empty in every other pack): each piece is one box in one block cell with a 16 x 16
picture on each face, as a ClassiCube block definition allows. A face shows the part of its picture the box covers.
The blocks themselves (ids, boxes, which slot on which face) are in dango/dango.js, HOUSE_BLOCKS.
"""
import numpy as np
import make_terrain as mt
import make_anims as ma


def rgb(h): h = h.lstrip('#'); return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
def hx(c): return '#%02x%02x%02x' % tuple(max(0, min(255, round(v))) for v in c)
def mix(a, b, t): return hx([x + (y - x) * t for x, y in zip(rgb(a), rgb(b))])
def times(c, f): return hx([v * f for v in rgb(c)])
def S(rows, palette): return {'rows': rows, 'palette': palette}

ACCENTS = {'lavender': '#cdb6f4', 'mint': '#97dfc6', 'peach': '#fdbd98', 'sky': '#a3d1f8', 'butter': '#f9dc85',
           'rose': '#f698ad', 'ink': '#9d8dd8', 'dango': '#f9bdd0'}

# ---------- the land: the same for everyone ----------
LAND = {
    'calm': True, 'grass_blades': 6, 'dirt_specks': 5, 'leaf_holes': .1, 'crack': .94,
    'wool_style': 'glaze', 'water_style': 'calm',
    'grass': ['#a3d69c', '#acdca4', '#b5e2ac', '#bee7b4', '#c8ecbd'], 'grass_blade': '#dcf6d0',
    'dirt': ['#c79f86', '#cfa88f', '#d7b299', '#debca3', '#e5c6ae'], 'dirt_dark': '#b98e76', 'dirt_light': '#f0d8c4',
    'stone': ['#b4afbb', '#bcb7c3', '#c4c0ca', '#ccc8d1', '#d4d1d8'], 'cobble_mortar': '#9d97a6',
    'moss': ['#93c48d', '#9fce98', '#acd8a4'],
    'bedrock': ['#5f5870', '#6d667e', '#7c758c', '#8b859a', '#9a94a8'],
    'sand': ['#f0dfc0', '#f4e5c9', '#f7ebd3', '#faf0dc', '#fdf5e6'],
    'gravel': ['#c4bbb8', '#cdc5c1', '#d6cfcb', '#b9b0ae', '#dcd5cf', '#c9beba'],
    'wood': ['#dcb68d', '#e2be96', '#e8c7a0', '#eecfaa', '#f3d8b6'], 'wood_seam': '#c0946d', 'wood_joint': '#cda27a',
    'bark': ['#a98270', '#b48d7a', '#bf9985', '#caa592'],
    'log_ring_light': '#f3dfcd', 'log_ring_dark': '#e2c4ae', 'log_heart': '#d3ae98',
    'water': ['#93c9e8', '#9dd0ec', '#a7d6ef', '#b2dcf2'], 'water_ripple': '#dcf2fb', 'water_ripples': 7,
    'water_alpha_calm': 205,
    'lava': ['#e5764f', '#ee8a5c', '#f59f6b', '#fab67d', '#fdcf94'],
    'obsidian': ['#4a4163', '#544a70', '#5e547d', '#695f8a', '#776d99'], 'obsidian_glint': '#b3a6da',
    'snow': ['#eef2f8', '#f3f6fa', '#f8fafc', '#fdfdff'], 'ice': ['#bfe2f3', '#c9e7f5', '#d4ecf8', '#dff2fa'],
    'magma': ['#6b4a52', '#77545b', '#835f65'], 'magma_glow': ['#f59a6b', '#fdd394'],
    'stone_brick': ('#c0bbc8', '#c9c4d0', '#d1cdd7'), 'stone_brick_mortar': '#a39dac',
    'iron': ['#d3d5de', '#dcdee5', '#e5e6ec', '#eeeff3'], 'gold': ['#eecb74', '#f3d587', '#f7df9a', '#fbe9b0'],
    'pillar': ['#f0e9de', '#f4eee4', '#f8f3ea', '#fcf8f1'], 'ceramic': ('#fdf6ec', '#d9e8ea'),
    'spines': ['#e8979d', '#94b8e4', '#9ccc9c', '#f0d08a', '#b7a0de', '#8fcfc9', '#f0b48e'],
    'tnt_red': ['#e58482', '#ea908c', '#ef9d98'], 'tnt_label': '#fff6e8', 'tnt_mark': '#5a4f6e', 'tnt_end': '#d0726f',
    'tnt_hole': '#a35557', 'tnt_fuse': '#8a8296',
    'sponge': ['#f0d98a', '#f4e097', '#f7e7a6', '#faedb5'], 'sponge_hole': '#d5b968',
    'glass_frame': '#e4f1f8', 'glass_glint': '#ffffff',
    'ore_gold': ['#efc766', '#fbe39a'], 'ore_iron': ['#dfb294', '#f0cdb3'], 'ore_coal': ['#6a6478', '#7c768a'],
    # the wool: a little stronger, so there are bright colours to build with (DG38)
    'wools': {64: '#e5737a', 65: '#f29d64', 66: '#f4d365', 67: '#aed66f', 68: '#74bf80', 69: '#5fbd9e', 70: '#73d0ca',
              71: '#74b7ea', 72: '#7392e0', 73: '#857ad4', 74: '#ab80da', 75: '#d981c8', 76: '#f38fb1', 77: '#4a4358',
              78: '#a6a1b0', 79: '#fbf7ef', 80: '#fbd0dc', 81: '#669a72', 82: '#a67c5b', 83: '#5763a4', 84: '#52c4b8'},
}
SKEWER = ['.......ss.......', '.....aaaaaa.....', '....aaGGGaaa....', '....aaGGGaaa....', '.....111111.....',
          '.....bbbbbb.....', '....bbGGGbbb....', '....bbGGGbbb....', '.....222222.....', '.....cccccc.....',
          '....ccGGGccc....', '....ccGGGccc....', '.....333333.....', '.......sS.......', '.......sS.......',
          '.......sS.......']
FLOWER = ['................', '................', '.....pp.pp......', '....pPPpPPp.....', '....pPPPPPp.....',
          '.....pPYPp......', '....pPPPPPp.....', '....pPPpPPp.....', '.....pp.pp......', '.......g........',
          '...l...g........', '...ll..g..l.....', '....ll.g.ll.....', '.....llgll......', '.......g........',
          '.......g........']


def balls(accent):
    """The skewer's three dumplings, top to bottom: (rim, body)."""
    c = ACCENTS[accent]
    if accent == 'dango': return [('#d9748f', '#f9a9bf'), ('#cdbca6', '#fff6e6'), ('#74ad66', '#a9dc93')]
    return [(times(c, .72), c), (times(c, .86), mix(c, '#ffffff', .6)), (times(c, .6), times(c, .84))]


def blocks(accent, storybook, merge):
    """make_terrain's 'blocks' entry for one colour: Storybook's shapes in Dango's colours, and the furniture."""
    SB = storybook['sprites']; c = ACCENTS[accent]
    deep, mid, light = times(c, .72), times(c, .86), mix(c, '#ffffff', .5)
    leaf = {'g': '#7db878', 'l': '#98cf90'}
    pal = {'G': '#fffbd9', 's': '#e2bd8d', 'S': '#c99f6e'}
    for k, a, (rim, body) in zip('123', 'abc', balls(accent)): pal[k] = rim; pal[a] = body
    pale = lambda t: mix(c, '#ffffff', t)
    ch = dict(LAND, leaves=[times(c, .91), times(c, .96), c, pale(.28), pale(.5)],
              bricks=(times(c, .9), times(c, .95), c, pale(.15)), bricks_mortar='#fbf3e8',
              pane=[mid, c, pale(.3), pale(.6), '#fff3cf'], pane_alpha=125, pane_sparkle='#ffffff', pane_sparkles=8,
              pane_edge=[mid, c, pale(.3), pale(.55)])
    ch['sprites'] = {
        'brown_mushroom': S(SB['brown_mushroom']['rows'], {'b': '#d3a98a', 'B': '#e6c4a8', 'D': '#b98a6d', 's': '#fbf3e6', 'S': '#e3d5c2'}),
        'rope': S(SB['rope']['rows'], {'a': '#e3cba0', 'b': '#cbae80'}),
        'fire': S(SB['fire']['rows'], {'o': '#ee8a62', 'y': '#f7a870', 'Y': '#fccb86', 'W': '#fff0be'}),
        'light': S(SKEWER, pal),
        'rose': S(FLOWER, dict(leaf, p=mid, P=c, Y='#ffe9a3')),
        'dandelion': S(SB['dandelion']['rows'], dict(leaf, y=light, Y='#fffaf2', o=mid)),
        'sapling': S(SB['sapling']['rows'], {'l': mid, 'L': light, 'b': '#b48d7a'}),
        'red_mushroom': S(SB['red_mushroom']['rows'], {'r': c, 'R': deep, 'W': '#fffaf2', 's': '#fbf3e6', 'S': '#e3d5c2'}),
    }
    out = merge(storybook, ch)
    out['extra'] = lambda: furniture(accent)      # make_terrain.build puts these in their slots
    return out


# ---------- the furniture ----------
SLOTS = {k: 112 + i for i, k in enumerate(
    ['wall', 'skirt', 'floor', 'tvf', 'tvs', 'tvt', 'ant', 'dlf', 'dt', 'ds', 'drf', 'cs', 'ct', 'gt', 'gs', 'ceil',   # 112-127
     'boards', 'mat', 'mside', 'cushA', 'cushB', 'tt', 'tl', 'tm', 'tr', 'te', 'pot', 'ps', 'pt', 'vs', 'vt', 'cs2', 'ct2',   # 128-144
     'leafu', 'green', 'greenu', 'ladder',   # 145-148
     'fire1', 'fire2', 'fire3', 'win', 'stain', 'rug1', 'rug2', 'rug3', 'rug4', 'rug5', 'rug6', 'bk1', 'bk2', 'bk3', 'shelf',   # 149-163
     'lamp1', 'lamp2', 'lamp3', 'quill', 'rec1', 'rec2', 'type1', 'type2', 'type3', 'jar1', 'jar2', 'mug1', 'mug2', 'mug3',   # 164-177
     'plant', 'sunny', 'guitar', 'pad1', 'pad2',   # 178-182
     'walnut', 'chkMint', 'chkRose', 'chkDiner', 'plaidNavy', 'plaidRed', 'carpet', 'comb', 'weave',   # floors, 183-191
     'panel', 'strPeach', 'strButter', 'strLilac', 'knit', 'tileWhite', 'tileSky', 'stars', 'hearts'])}  # walls, 192-200
PAL = {'o': '#7e6cab', 'b': '#e1d9f6', 'B': '#cfc4ec', 'k': '#574b70', 'g': '#7ea6c9', 'G': '#a9cfe6', 'h': '#9fcf9a',
       'H': '#c5e6b6', 'w': '#fdfaf4', 'p': '#f6a9bf', 'y': '#f8dc8e', 'm': '#a5dcc4', 'c': '#fbd2b4', 't': '#d9a878',
       'T': '#e9c093', 'd': '#c08d60', 'e': '#efcda4', 'n': '#a37650', 'a': '#a596c9', 'r': '#ee7f8c', 'u': '#7fb6ea',
       'l': '#8fcc96'}
E = '.' * 16


def soft(cols, seed, grainy=False):
    """A softly mottled face. grainy: without the pack's calmer grain (the tatami and the tabletop, as approved)."""
    P = mt.P
    if grainy: mt.P = None
    try: return mt.ramp(mt.mix_noise(seed), cols)
    finally: mt.P = P


def house_pictures(accent):
    """Popcorn tea's furniture (DG44 to DG46), and the wallpaper: her lavender for ink, the tea room's pink with no pet,
    the same paleness of the pet's own colour for the others."""
    def pic(rows):
        assert len(rows) == 16 and all(len(r) == 16 for r in rows), [len(r) for r in rows]
        return mt.sprite_from(rows, PAL)
    if accent == 'ink': cols, band, line = ['#ddd0fa', '#e0d5fb', '#e4dafc', '#e8dffd'], '#ffffff', '#b9a8e4'
    elif accent == 'dango': cols, band, line = ['#ffe6e0', '#ffe8e2', '#ffebe5', '#ffede8'], '#ffc9d8', '#f290aa'
    else:
        c = ACCENTS[accent]; cols = [mix(c, '#ffffff', t) for t in (.60, .64, .68, .72)]; band = '#ffffff'; line = times(c, .9)
    wall = soft(cols, 60); sk = wall.copy(); sk[12:15] = mt.hexc(band); sk[15] = mt.hexc(line)
    if accent != 'dango': sk[11, :, :3] *= .97
    fl = soft(['#f1e4d3', '#f4e8d9', '#f7ecdf', '#f9f0e5'], 61); fl[15, :, :3] *= .965; fl[:, 15, :3] *= .965
    ce = soft(['#f7ead0', '#f9eed8', '#fbf2df'], 62); ce[0] = ce[:, 0] = mt.hexc('#e3c79f'); ce[8] = mt.hexc('#ecd6b4')
    return {
        'wall': wall, 'skirt': sk, 'floor': fl, 'ceil': ce,
        'tvf': pic(['.oooooooooooooo.', '.obbbbbbbbbbbbo.', '.obkkkkkkkkbbbo.', '.obkGGGGGGkbpbo.', '.obkGwGGGGkbbbo.',
                    '.obkGGGGyGkbybo.', '.obkGGHHGGkbbbo.', '.obkHHHHHHkboao.', '.obkhhhhhhkbbbo.', '.obkkkkkkkkbbbo.',
                    '.obbbbbbbbbbbbo.', '.oooooooooooooo.'] + ['..oo........oo..'] * 4),
        'tvs': pic(['.oooooooooooooo.', '.oBBBBBBBBBBBBo.', '.oBBBBBBBBBBBBo.', '.oBBaBaBaBaBBBo.', '.oBBBBBBBBBBBBo.',
                    '.oBBaBaBaBaBBBo.', '.oBBBBBBBBBBBBo.', '.oBBaBaBaBaBBBo.', '.oBBBBBBBBBBBBo.', '.oBBBBBBBBBBBBo.',
                    '.oBBBBBBBBBBBBo.', '.oooooooooooooo.'] + ['...oo......oo...'] * 4),
        'tvt': pic([('o' * 16) if y in (0, 15) else 'o' + 'b' * 14 + 'o' for y in range(16)]),
        'ant': pic([E] * 7 + ['..aa........aa..', '...aa......aa...', '....a......a....', '....aa....aa....',
                              '.....a....a.....', '.....aa..aa.....', '......a..a......', '......aaaa......', '.....oooooo.....']),
        'dt': pic([('t' * 16) if y in (1, 14) else ('T' * 5 + 'e' * 3 + 'T' * 8 if y % 5 == 3 else 'T' * 16) for y in range(16)]),
        'dlf': pic(['d' * 16, 'T' * 16, 't' * 16, '.nneeeeeeeeeeee.', '.nneeeeeeeeeeee.', '.nneeeeeddeeeee.',
                    '.nneeeeeeeeeeee.', '.nndddddddddddd.'] + ['.nn.............'] * 8),
        'drf': pic(['d' * 16, 'T' * 16, 't' * 16] + ['.............nn.'] * 13),
        'ds': pic(['d' * 16, 'T' * 16, 't' * 16] + ['.nn..........nn.'] * 13),
        'cs': pic([E] * 10 + ['....oooooooo....', '....wwwwwwwo....', '....mmmmmmmm....', '....owwwwwww....',
                              '....pppppppp....', '....pwwwwwwp....']),
        'ct': pic([E] * 4 + ['....oooooooo....', '....oBBBBBBo....', '....oByyyyBo....', '....oByppyBo....',
                             '....oByyyyBo....', '....oBBBBBBo....', '....oBaaaaBo....', '....oooooooo....'] + [E] * 4),
        'gt': pic([E] * 5 + ['...oooooooooo...', '...obkbbbbrbo...', '...okkkbbybuo...', '...obkbaablbo...',
                             '...obbbbbbbbo...', '...obbo..obbo...'] + [E] * 5),
        'gs': pic([E] * 13 + ['...oooooooooo...', '...oBBBBBBBBo...', '...oooooooooo...']),
    }


def tea_pictures(accent):
    """The tea room's (DG47, DG48): the cushions and the plate of dango in the skewer's colours."""
    P = dict(PAL, **{'q': '#b9814f', 'Q': '#cc9560', 'z': '#a06c3f', 'i': '#8fbf86', 'W': '#ffffff', 'j': '#e8ddcf',
                     'f': '#7fb08c', 'F': '#9ccaa4', 'D': '#5f8f70',
                     '1': '#f7a8be', '2': '#fff3e2', '3': '#a5d890', 'x': '#dd8aa2', 'v': '#83b974'})
    if accent != 'dango':
        (r1, b1), (r2, b2), (r3, b3) = balls(accent)
        P.update({'1': b1, 'x': r1, '2': b2, '3': b3, 'v': r3})
    def pic(rows):
        assert len(rows) == 16 and all(len(r) == 16 for r in rows), [len(r) for r in rows]
        return mt.sprite_from(rows, P)
    def disc(base, rim, mid, dot):
        im = base.copy()
        for y in range(16):
            for x in range(16):
                d = np.hypot(x - 7.5, y - 7.5)
                if d < 7.6: im[y, x] = mt.hexc(P[rim] if d > 6.4 else P[dot] if d < 1.2 else P[mid])
        return im
    mat = soft(['#dfe0a8', '#e4e4b0', '#e9e8b9', '#eeecc3'], 70, True); mat[::2, :, :3] *= .985
    edged = mat.copy(); edged[0] = edged[15] = mt.hexc(P['i'])
    table = lambda l, r: pic(['z' * 16, 'Q' * 16, 'q' * 16, 'z' * 16] + [('zz' if l else '..') + '.' * 12 + ('zz' if r else '..')] * 12)
    plate = pic([E, '..WWWWWWWWWWWW..', '.WWWWWWWWWWWWWW.', '.WW11.22.33..WW.', '.WW111222333tWW.', '.WW111222333ttW.',
                 '.WWxx1jj2vv3WWW.', '.WWWWWWWWWWWWWW.', '.WW11.22.33..WW.', '.WW111222333tWW.', '.WW111222333ttW.',
                 '.WWxx1jj2vv3WWW.', '.WWWWWWWWWWWWWW.', '.WWWWWWWWWWWWWW.', '..WWWWWWWWWWWW..', E])
    near = np.add.outer(np.abs(np.arange(16) - 7.5), np.abs(np.arange(16) - 7.5)) < 12
    plate[(plate[..., 3] == 0) & near] = mt.hexc('#ffffff')
    fl = soft(['#ecd3ac', '#f0d9b4', '#f3dfbd', '#f6e4c6'], 72); fl[3::4, :, :3] *= .93
    return {
        'boards': fl, 'mat': edged, 'mside': pic([E] * 8 + ['Q' * 16] + ['q' * 16] * 6 + ['z' * 16]),
        'cushA': disc(mat, 'x', '1', '2'), 'cushB': disc(mat, 'v', '3', '2'),
        'tt': soft(['#c08a56', '#c7915c', '#ce9963', '#d5a16b'], 71, True),
        'tl': table(1, 0), 'tm': table(0, 0), 'tr': table(0, 1), 'te': table(1, 1),
        'pot': pic([E] * 4 + ['......DDDD......', '.....D....D.....', '....D..DD..D....', '....D.ffff.D....',
                              '....DfFFFFfD....', '.D..fFFWFFFf....', '.fD.fFWFFFFf....', '..ffFFFFFFFf....',
                              '...fFFFFFFFf....', '....fFFFFFFf....', '....DffffffD....', '.....DDDDDD.....']),
        'ps': pic([E] * 14 + ['.WWWWWWWWWWWWWW.', '..jjjjjjjjjjjj..']), 'pt': plate,
        'vs': pic(['..WWWWWWWWWWWW..', '..jWWWWWWWWWWj..'] + ['...WWWWWWWWWW...'] * 3 + ['...W1WW2WW3WW...', '...WWWWWWWWWW...']
                  + ['...WWWWWWWWWj...'] * 7 + ['...jWWWWWWWjj...', '....jjjjjjjj....']),
        'vt': pic([E] * 2 + ['..WWWWWWWWWWWW..'] + ['..WnnnnnnnnnnW..'] * 10 + ['..WWWWWWWWWWWW..'] + [E] * 2),
        'cs2': pic([E] * 12 + ['.....WWWWW......', '.....33333......', '.....WWWWW......', '.....jjjjj......']),
        'ct2': pic([E] * 5 + ['.....WWWWW......', '.....W333W......', '.....W333W......', '.....W333W......', '.....WWWWW......'] + [E] * 6),
    }


GREEN = ['#86bf8c', '#90c895', '#9bd19e', '#a7daa9', '#b6e3b5']      # the Woods' green leaves: the same for everyone (DG68)
UNDER = 1.2                                                         # how much lighter the leaves' undersides are (DG69: a touch)


def wood_pictures(accent):
    """The Woods' leaves and the ladder. The game darkens every bottom face to half, so the leaves' undersides get a paler
    picture of their own."""
    def leaf(cols):
        keep = mt.P['leaves']; mt.P['leaves'] = cols
        try: return mt.leaves()
        finally: mt.P['leaves'] = keep
    def lighter(c):                       # brighter while the colour has room, then paler (paler alone turns pinks grey)
        room = min(UNDER, 255 / max(rgb(c))); return mix(times(c, room), '#ffffff', UNDER - room)
    def under(cols): return leaf([lighter(c) for c in cols])
    P = dict(PAL)
    rung, gap = '..tT' + 'e' * 8 + 'Tt..', '..tT........Tt..'
    shade = '..tT' + 'd' * 8 + 'Tt..'
    return {'leafu': under(mt.P['leaves']), 'green': leaf(GREEN), 'greenu': under(GREEN),
            'ladder': mt.sprite_from([gap, rung, shade, gap] * 4, P)}


WOOD = ['#e3b98c', '#e9c093', '#eec79b', '#f2d0a8']                 # the desk's wood, softly mottled


def room_pictures(accent):
    """Stage 3 (DG83, DG85): more furniture, and a small set of floors and wall patterns, after Atmochi's rooms but all our
    own drawing. The furniture's cloth and paint follow the pet's colour; floors and patterned walls keep their own."""
    c = ACCENTS[accent]; deep, mid = times(c, .68), times(c, .85); pale = lambda t: mix(c, '#ffffff', t)
    ink, cream, white = '#6b5a8e', '#fdf6ea', '#fffdf8'
    def blank(w=16, h=16): return np.zeros((h, w, 4))
    def box(im, x0, y0, x1, y1, col): im[y0:y1 + 1, x0:x1 + 1] = mt.hexc(col)
    def dots(im, col, *xy):
        for x, y in xy: im[y, x] = mt.hexc(col)
    def disc(im, cx, cy, r, col):
        for y in range(im.shape[0]):
            for x in range(im.shape[1]):
                if np.hypot(x - cx, y - cy) <= r: im[y, x] = mt.hexc(col)
    def rows(art, pal):
        assert len(art) == 16 and all(len(r) == 16 for r in art), [len(r) for r in art]
        return mt.sprite_from(art, pal)
    out = {}
    # the fireplace: cream stones, a wooden mantel, a small fire
    st = soft(['#e6d9d0', '#ebe0d8', '#f0e6de'], 80)
    for y in range(4, 16, 4):
        st[y] = mt.hexc('#cdbbb4')
        for x in range((y // 4 % 2) * 4 + 1, 16, 8): st[y:y + 4, x] = mt.hexc('#cdbbb4')
    box(st, 0, 0, 15, 2, '#d9a878'); box(st, 0, 0, 15, 0, '#efcda4'); box(st, 0, 3, 15, 3, '#b3917c')
    fr = st.copy(); box(fr, 3, 6, 12, 15, '#a08a8c'); box(fr, 4, 6, 11, 6, '#a08a8c'); box(fr, 4, 7, 11, 15, '#4f3d52')
    box(fr, 4, 14, 11, 15, '#8a5f4a'); dots(fr, '#b98a68', (5, 14), (8, 14), (10, 15), (6, 15))
    for x, top in zip(range(4, 12), (13, 11, 12, 9, 8, 11, 10, 13)):
        box(fr, x, top, x, 13, '#f28a5c')
        if top < 12: box(fr, x, top + 2, x, 13, '#fbc070')
        if top < 10: box(fr, x, top + 3, x, 13, '#fff0b8')
    wd = soft(WOOD, 81); wd[5::5, :, :3] *= .94
    out.update(fire1=fr, fire2=st, fire3=wd)
    # windows: a white frame with little curtains, the garden behind it; and coloured glass
    w = blank()
    for a in ((0, 0, 15, 1), (0, 14, 15, 15), (0, 0, 1, 15), (14, 0, 15, 15), (7, 2, 8, 13), (2, 7, 13, 8)): box(w, *a, white)
    for a in ((2, 13, 13, 13), (2, 2, 2, 13)): box(w, *a, '#dcd2e6')
    for i, n in enumerate((5, 4, 3, 2, 2, 1)): box(w, 1, 1 + i, 1 + n, 1 + i, c if i % 2 else pale(.25)); box(w, 14 - n, 1 + i, 14, 1 + i, c if i % 2 else pale(.25))
    box(w, 0, 0, 15, 0, deep); out['win'] = w
    g = blank(); jewels = ['#f3a0b4', '#f8d98a', '#9fd8c4', '#a4c4f2', '#c9b0f0', '#f7b993']
    for y in range(16):
        for x in range(16):
            u, v = (x + y) // 5, (x - y + 20) // 5
            g[y, x] = mt.hexc(ink if (x + y) % 5 == 0 or (x - y + 20) % 5 == 0 else jewels[(u * 2 + v) % 6])
    disc(g, 7.5, 7.5, 4.2, ink); disc(g, 7.5, 7.5, 3.3, '#fff0b0'); disc(g, 7.5, 7.5, 1.6, '#f3a0b4')
    for a in ((0, 0, 15, 0), (0, 15, 15, 15), (0, 0, 0, 15), (15, 0, 15, 15)): box(g, *a, '#8d7bb5')
    out['stain'] = g
    # the rug, three blocks by two, laid into the floor
    r = blank(48, 32); r[:] = mt.hexc(pale(.45)); box(r, 0, 0, 1, 31, white); box(r, 46, 0, 47, 31, white)
    r[::2, 0] = r[::2, 47] = mt.hexc(pale(.7))
    box(r, 2, 0, 45, 31, mid); box(r, 4, 2, 43, 29, white); box(r, 5, 3, 42, 28, pale(.45))
    for x in range(9, 40, 6):
        for y in (6, 25): dots(r, white, (x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1))
    for y in range(32):
        for x in range(48):
            d = abs(x - 23.5) / 15 + abs(y - 15.5) / 8.5
            if d < 1: r[y, x] = mt.hexc(mid if d > .82 else white if d > .66 else c)
    for dx in (-3, 0, 3): disc(r, 23.5 + dx * 1.5, 15.5, 1.8, white)
    for i in range(6): out['rug%d' % (i + 1)] = r[(i // 3) * 16:(i // 3) * 16 + 16, (i % 3) * 16:(i % 3) * 16 + 16].copy()
    # the bookcase, two blocks tall
    b = blank(16, 32); b[:] = mt.hexc('#e9c093'); box(b, 0, 0, 15, 0, '#efcda4'); box(b, 0, 31, 15, 31, '#c08d60')
    books = ['#f3a0b4', c, '#f8dc8e', '#a5dcc4', '#a9c8f0', '#fbd2b4', '#cdb6f4', white]; q = mt.rng(82)
    for k, y in enumerate((2, 9, 17, 24)):
        box(b, 2, y, 13, y + 5, '#b98660'); x = 2
        while x < 13:
            if (k == 1 and x == 8): disc(b, 11, y + 3.4, 2.1, mid); dots(b, white, (10, y + 3)); break
            if (k == 2 and x == 2): box(b, 3, y + 3, 5, y + 5, '#e39a7c'); box(b, 2, y + 1, 6, y + 2, '#8fcc96'); x = 8; continue
            wide = 1 + int(q.integers(0, 2)); wide = min(wide, 13 - x + 1); h = int(q.integers(0, 2)); col = books[int(q.integers(0, 8))]
            if k == 1 and x < 8: wide = min(wide, 8 - x)
            box(b, x, y + 1 - h, x + wide - 1, y + 5, col)
            if wide > 1: box(b, x + wide - 1, y + 1 - h, x + wide - 1, y + 5, times(col, .88))
            x += wide
        box(b, 1, y + 6, 14, y + 6, '#d9a878')
    side = soft(WOOD, 83); side[:, 0] = side[:, 15] = mt.hexc('#d9a878')
    out.update(bk1=b[:16].copy(), bk2=b[16:].copy(), bk3=side)
    sh = soft(WOOD, 84); sh[2] = mt.hexc('#c99b6c'); sh[0] = mt.hexc('#f3d8b4'); out['shelf'] = sh
    # lamps: a tall one in two halves, and a small one for a table
    glow = {'D': deep, 'c': mid, 'C': c, 'L': pale(.45), 'Y': '#fff3c4', 'n': '#a37650', 'd': '#c99b6c', 'o': '#e9c093'}
    out['lamp1'] = rows(['.......dn.......'] * 13 + ['......oodn......', '....ooooddnn....', '....dddddnnn....'], glow)
    out['lamp2'] = rows([E, E, '.....DDDDDD.....', '....cCLLLCCc....', '....CLYYYLCc....', '...cCLYYYLCCc...', '...CLYYYYYLCc...',
                         '..cCLYYYYYLCCc..', '..CLYYYYYYYLCc..', '..DDDDDDDDDDDD..', '...Y.Y.Y.Y.Y....', '.......dn.......', '.......dn.......',
                         '.......dn.......', '.......dn.......', '.......dn.......'], glow)
    out['lamp3'] = rows([E] * 5 + ['.....DDDDDD.....', '....cCLYYLCc....', '....CLYYYYLc....', '...cCLYYYYLCc...', '...DDDDDDDDDD...',
                         '.......dn.......', '......oodn......', '.....ooooddn....', '.....oooooddn...', '.....oooddnn....', '......ddnnn.....'], glow)
    # small things
    out['quill'] = rows([E] * 3 + ['...........ww...', '..........wWw...', '.........wWWw...', '........wWWa....', '........wWa.....', '.......wWa......',
                         '.......wa.......', '......ow........', '.....ooooo......', '....okkkkko.....', '....okpkkko.....', '....okkkkko.....', '.....ooooo......'],
                        {'w': pale(.35), 'W': white, 'a': c, 'o': '#4f436e', 'k': '#7566a3', 'p': '#b9aede'})
    t = blank(); box(t, 2, 2, 13, 13, mid); box(t, 3, 3, 12, 12, pale(.3)); disc(t, 7, 8, 4.2, '#4f436e'); disc(t, 7, 8, 2.9, '#6b5d8f'); disc(t, 7, 8, 1.3, '#f8dc8e')
    box(t, 12, 4, 12, 8, white); dots(t, white, (11, 9), (10, 10)); out['rec1'] = t
    t = blank(); box(t, 2, 11, 13, 15, mid); box(t, 3, 12, 12, 14, pale(.3)); dots(t, white, (4, 13), (6, 13)); box(t, 9, 13, 11, 13, deep); out['rec2'] = t
    t = blank(); box(t, 2, 8, 13, 15, mid); box(t, 3, 8, 12, 9, '#574b70'); box(t, 5, 8, 10, 9, white); box(t, 3, 10, 12, 14, pale(.3))
    for y in (11, 13): dots(t, white, *[(x, y) for x in range(4 + (y == 13), 12, 2)]); dots(t, ink, *[(x, y + 1) for x in range(4 + (y == 13), 12, 2)])
    out['type1'] = t
    t = blank(); box(t, 2, 3, 13, 12, mid); box(t, 3, 4, 12, 11, pale(.3)); box(t, 2, 4, 13, 5, '#574b70'); box(t, 5, 3, 10, 6, white); dots(t, '#b7a9d6', (6, 4), (8, 4), (9, 5), (7, 5))
    for y in (8, 10): dots(t, white, *[(x, y) for x in range(4, 12, 2)])
    out['type2'] = t
    t = blank(); box(t, 2, 8, 13, 15, mid); box(t, 4, 10, 11, 14, pale(.3)); box(t, 4, 8, 5, 9, '#574b70'); out['type3'] = t
    t = blank(); box(t, 4, 6, 11, 7, mid); box(t, 4, 6, 11, 6, c); box(t, 4, 8, 11, 15, '#cfeaf5'); box(t, 4, 8, 11, 8, '#a9d3e4')      # a glass jar with a lid
    for x, y in ((4, 13), (7, 13), (10, 13), (5, 11), (9, 11)): box(t, x, y, min(x + 2, 11), y + 1, '#dba56c'); dots(t, '#8a5a3c', (x + (y == 13), y))
    box(t, 4, 15, 11, 15, '#8fbdd0'); box(t, 5, 9, 5, 10, white); out['jar1'] = t
    t = blank(); box(t, 4, 4, 11, 11, mid); box(t, 5, 5, 10, 10, c); box(t, 7, 7, 8, 8, white); out['jar2'] = t
    t = blank(); box(t, 5, 10, 9, 15, c); box(t, 5, 10, 9, 10, white); box(t, 5, 15, 9, 15, mid); box(t, 6, 12, 7, 13, white); dots(t, mid, (10, 11), (11, 12), (11, 13), (10, 14)); out['mug1'] = t
    t = blank(); box(t, 5, 5, 9, 9, white); box(t, 6, 6, 8, 8, '#a9745a'); dots(t, '#d9ac8c', (7, 6)); box(t, 10, 7, 11, 7, mid); out['mug2'] = t
    t = blank(); box(t, 5, 10, 9, 15, c); box(t, 5, 10, 9, 10, white); box(t, 5, 15, 9, 15, mid); out['mug3'] = t
    pots = {'g': '#6fae78', 'G': '#8fcc96', 'H': '#b3e0b0', 'p': mid, 'P': c, 'q': deep, 'n': '#8a6a55', 'y': '#f6c94f', 'Y': '#fbe08a', 'b': '#a5714e', 't': '#d98f72', 'T': '#eba98b', 'u': '#bd745b'}
    out['plant'] = rows(['.....GG...GG....', '..GG.GHG.GHHG...', '.GHHG.HGGHGHG...', '.GHGHG.gGHHG....', '..GHHGg.gGG..GG.', '...GGg.g.g.GGHG.',
                         '.GG...gg.gGHHGG.', 'GHHGG..ggGHGHG..', 'GHGHGg.gg.GGG...', '.GHHGggggg......', '..GG...gg.......', '....qqqqqqqq....',
                         '....pPPPPPPp....', '.....pPPPPp.....', '.....pPPPPp.....', '......qqqq......'], pots)
    out['sunny'] = rows(['.....yy.yy......', '....yYYyYYy.....', '...yYYbbYYYy....', '...yYbbbbYy.....', '..yYYbbbbYYy....', '...yYYbbYYy.....',
                         '....yYYyYYy.....', '.....yygyy......', '.......g..GG....', '..GG...g.GHG....', '..GHG..gGHG.....', '...GHGggGG......',
                         '....uuuuuuuu....', '....tTTTTTTt....', '.....tTTTTt.....', '.....uuuuuu.....'], pots)
    out['guitar'] = rows(['......nnnn......', '......bBBb......', '......bBBb......', '.......BB.......', '.......BB.......', '.......BB.......',
                          '.......BB.......', '.....ooBBoo.....', '....oyYBBYyo....', '....oyYBBYyo....', '.....oYkkYo.....', '....oyYkkYyo....',
                          '...oyYYBBYYyo...', '...oyYYnnYYyo...', '....oyYYYYyo....', '..n..oooooo..n..'],
                         {'n': '#8a6a55', 'b': '#a37650', 'B': '#c99b6c', 'o': '#d8a95a', 'y': '#f3cd74', 'Y': '#fbe3a0', 'k': '#6b4f4a'})
    t = blank(); t[:] = mt.hexc(c); box(t, 1, 1, 14, 14, pale(.25)); box(t, 3, 3, 12, 12, c); disc(t, 7.5, 7.5, 1.2, white)
    for i in range(3, 6): dots(t, mid, (i, i), (15 - i, i), (i, 15 - i), (15 - i, 15 - i))
    out['pad1'] = t
    t = blank(); box(t, 0, 11, 15, 15, c); box(t, 0, 13, 15, 13, mid); box(t, 0, 15, 15, 15, deep); out['pad2'] = t
    # floors
    f = soft(['#a97c62', '#b0846a', '#b88c71', '#bf9479'], 85); f[3::4, :, :3] *= .88
    for y, x in ((0, 4), (4, 12), (8, 7), (12, 2)): f[y:y + 3, x, :3] *= .9
    out['walnut'] = f
    def check(a, b2, seed):
        im = soft([a, mix(a, '#ffffff', .12)], seed); other = soft([b2, mix(b2, '#ffffff', .12)], seed + 1)
        for y in range(16):
            for x in range(16):
                if (x // 8 + y // 8) % 2: im[y, x] = other[y, x]
        im[7::8, :, :3] *= .97; im[:, 7::8, :3] *= .97; return im
    out['chkMint'] = check('#b9e4d2', '#fbf7ee', 86); out['chkRose'] = check('#e0c8ec', '#fbf5f4', 88); out['chkDiner'] = check('#80779a', '#f6f2f4', 90)
    def plaid(a, b2, line):
        im = blank(); im[:] = mt.hexc(a)
        for y in range(16):
            for x in range(16):
                n = (2 <= x <= 7) + (2 <= y <= 7); im[y, x] = mt.hexc([a, mix(a, b2, .45), b2][n])
                if x == 12 or y == 12: im[y, x] = mt.hexc(mix(im_hex(im[y, x]), line, .6))
        return im
    def im_hex(v): return hx(v[:3])
    out['plaidNavy'] = plaid('#8c9ccb', '#6675ad', '#f8dc8e'); out['plaidRed'] = plaid('#e3959c', '#c76e7b', '#fbf3e6')
    f = soft(['#dc97a6', '#e19eac', '#e6a6b3'], 92)
    for x, y in ((3, 3), (11, 11)): dots(f, '#f9d9d4', (x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)); dots(f, '#f8dc8e', (x, y))
    out['carpet'] = f
    f = soft(['#f3cf85', '#f6d694', '#f9dea5'], 93)
    for y in range(16):
        for x in range(16):
            k = (y // 4) % 2; u = (x + 4 * k) % 8; v = y % 4
            if u == 0 and v > 0 or v == 0 and u in (1, 2, 6, 7): f[y, x] = mt.hexc('#dcae62')
    out['comb'] = f
    f = soft(['#ead6a6', '#efddb1', '#f3e4bd'], 94)
    for y in range(16):
        for x in range(16):
            if (x // 4 + y // 4) % 2: f[y, x, :3] *= .94 if y % 2 else 1.0
            else: f[y, x, :3] *= .94 if x % 2 else 1.0
    out['weave'] = f
    # walls: one cream panelling for the lowest block, and the patterns above it
    f = soft(['#fbe3bd', '#fde8c6', '#ffedd0'], 95); f[:, 3::8, :3] *= .93; f[:2] = mt.hexc('#fff3dc'); f[2] = mt.hexc('#ddbf95'); f[13] = mt.hexc('#e6caa2'); f[14:] = mt.hexc('#fff3dc')
    out['panel'] = f
    def stripes(a, b2, seed):
        im = soft([a, mix(a, '#ffffff', .1)], seed); im[:, 4:8] = im[:, 12:16] = mt.hexc(b2); im[:, 4] = im[:, 12] = mt.hexc(mix(a, b2, .6)); return im
    out['strPeach'] = stripes('#fbc6ab', '#ffeccf', 96); out['strButter'] = stripes('#f6dc92', '#fff3cc', 97); out['strLilac'] = stripes('#cdbaf0', '#efe8fb', 98)
    f = blank(); f[:] = mt.hexc('#d87f88')
    for y, art in enumerate(('w...w...w...w...', '.w.w.w.w.w.w.w.w', '..w...w...w...w.', '................', '.......w........', '......www.......', '.....wwwww......',
                             '....www.www.....', '.....wwwww......', '......www.......', '.......w........', '................', 'p.p.p.p.p.p.p.p.', '.p.p.p.p.p.p.p.p', '................', '................')):
        for x, ch in enumerate(art):
            if ch != '.': f[y, x] = mt.hexc('#fdf0e6' if ch == 'w' else '#f3b9b6')
    out['knit'] = f
    def tiles(a, line, seed):
        im = soft([a, mix(a, '#ffffff', .35), mix(a, '#ffffff', .6)], seed)
        for i in (0, 8): im[i] = mt.hexc(line); im[:, i] = mt.hexc(line); im[i + 1, i + 1:i + 3] = mt.hexc('#ffffff'); im[i + 1, (i + 9) % 16:(i + 9) % 16 + 2] = mt.hexc('#ffffff')
        return im
    out['tileWhite'] = tiles('#f1f2f6', '#cfd2e2', 99); out['tileSky'] = tiles('#b4dbe8', '#eef8fa', 100)
    f = soft(['#595291', '#5f5899', '#665fa1'], 101); s = '#fbe9a8'
    dots(f, s, (4, 2), (3, 3), (4, 3), (5, 3), (4, 4), (12, 10), (11, 11), (12, 11), (13, 11), (12, 12)); dots(f, '#cfc6f2', (10, 3), (1, 9), (7, 7), (6, 13), (14, 5)); out['stars'] = f
    f = soft(['#fbdde6', '#fce3ea', '#fde8ee'], 102)
    for ox, oy in ((1, 2), (9, 10)):
        for y, art in enumerate(('.hh.hh.', 'hhhhhhh', '.hhhhh.', '..hhh..', '...h...')):
            for x, ch in enumerate(art):
                if ch == 'h': f[oy + y, (ox + x) % 16] = mt.hexc('#f29ab4')
    out['hearts'] = f
    return out


def furniture(accent):
    """{slot: picture} for make_terrain.build."""
    pics = dict(house_pictures(accent), **tea_pictures(accent), **wood_pictures(accent), **room_pictures(accent))
    assert set(pics) == set(SLOTS), set(pics) ^ set(SLOTS)
    return {SLOTS[k]: im for k, im in pics.items()}


# ---------- the lamp's movement (approved Dec 26) ----------
def skewer_frame(a, t):
    """Each dumpling's light swells and sinks a little after the one below it, so a soft glow climbs the stick."""
    rows, pal = ma.sprite_rows('light'); img = mt.sprite_from(rows, pal)
    core = mt.hexc(pal['G'])[:3]; warm = mt.hexc('#ffe2a0')[:3]
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            i = 0 if 1 <= y <= 3 else 1 if 5 <= y <= 7 else 2 if 9 <= y <= 11 else None
            if i is None or ch not in 'abcG': continue
            body = mt.hexc(pal['abc'[i]])[:3]; d = float(ma.turn(t, 1, -1.1 * (2 - i))) * a.get('breathe', .22)
            if ch == 'G': img[y, x, :3] = core + (warm - core) * max(0, min(1, -d * 3))   # dimmer = a warmer light, never grey
            else: img[y, x, :3] = body + (core - body) * max(-.05, min(.6, d * (1 if 5 <= x <= 9 else .55)))
    return img


ma.KINDS['skewer'] = skewer_frame
ANIMS_SKEWER = {'kind': 'skewer', 'slot': 96, 'frames': 12, 'delay': 4, 'breathe': .22}
