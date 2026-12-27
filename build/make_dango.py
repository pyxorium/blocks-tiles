"""Dango Blocks: the Dango pack's colours, sprites, furniture and lamp movement (make_pack.py's dango-... themes). CC0,
all our own drawing. Approved Dec 26 as mockups (claude/dango-blocks-plan.md, DG38 to DG48); moved here in stage 2.

One set of blocks for everyone; blocks(accent) recolours the special things (DG39): blossom, flowers, lamp, gateway,
bricks, and the house's wallpaper and cushions. Accents: Atmochi's seven colours in our own shades, and 'dango' (no
pet: pink, white and green).

The furniture (slots 112 to 148, empty in every other pack): each piece is one box in one block cell with a 16 x 16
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
     'leafu', 'green', 'greenu', 'ladder'])}  # 145-148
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


def furniture(accent):
    """{slot: picture} for make_terrain.build."""
    pics = dict(house_pictures(accent), **tea_pictures(accent), **wood_pictures(accent))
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
