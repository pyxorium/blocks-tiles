"""Thunderbird Blocks: builds a whole texture pack (default.zip) from code. CC0.
Draws the blocks (make_terrain.py), the menus, crosshair, player skin, rain, snow and clouds, and zips them.
Every colour and sprite of a pack lives in THEMES, so a new pack is a new entry (Winter is Storybook with changes).
Usage: python3 make_pack.py OUT_DIR [theme] [--no-round8] [--no-anims]
  theme: storybook (the default), winter, mandala (Mandala Blocks' pack, stage 2), or Dango Blocks' eight: dango-dango
         (no pet: pink, white and green), dango-lavender, -mint, -peach, -sky, -butter, -rose, -ink (make_dango.py)
  --no-round8: leave out round 8's new textures (slots 96 to 98) and the animations; Storybook then gives version 5's
               pack byte for byte
  --no-anims: leave out the animations (animations.png, animations.txt); each pack then comes out byte for byte as
              published in Thunderbird Blocks version 9 and Mandala Blocks version 4
The animations (pack animations round, Dec 15): each theme's 'anims' list says which slots move, how many frames and
how long each is held; make_anims.py draws the frames from each slot's still picture. Check with check_anims.py.
"""
import sys, os, copy, zipfile
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_terrain
import make_anims
import make_dango


def S(rows, palette):
    """A 16 x 16 sprite: 16 strings of 16 characters ('.' = transparent), each other character a palette colour."""
    return {'rows': rows, 'palette': palette}


# ======================================================================================
# Storybook (the built-in pack since stage 3; approved Dec 6). Moved here word for word
# from make_terrain.py in round 8: the pictures come out the same.
# ======================================================================================
STORYBOOK_BLOCKS = {
    'grass': ['#3b7029', '#46822f', '#529336', '#5fa13f', '#6dad49'], 'grass_blade': '#8fcd63',
    'dirt': ['#5b3b24', '#6b4529', '#7a5031', '#8a5d3a', '#9a6a44'], 'dirt_dark': '#3f2817', 'dirt_light': '#a88866',
    'stone': ['#6c6e72', '#7a7c80', '#878a8e', '#93969a', '#a1a4a8'], 'cobble_mortar': '#4b4c50',
    'moss': ['#3d6b2a', '#4c7f33', '#5c923d'],
    'bedrock': ['#1f1f22', '#333338', '#4a4a50', '#62626a', '#7d7d86'],
    'sand': ['#d9c58f', '#e2cf99', '#e9d7a3', '#efdeab', '#f4e6b8'],
    'gravel': ['#7d7772', '#8c867f', '#9a948c', '#6e6a66', '#a49a8c', '#857a6e'],
    'wood': ['#8c6034', '#9a6c3b', '#a87843', '#b5844c', '#c19156'], 'wood_seam': '#5e3d1f', 'wood_joint': '#6d4826',
    'bark': ['#4a3420', '#56402a', '#634a31', '#70553a'],
    'log_ring_light': '#c19156', 'log_ring_dark': '#a87843', 'log_heart': '#8c6034',
    'leaves': ['#2f6224', '#3a7429', '#468530', '#55963a', '#66a647'],
    'water': ['#2f5fb8', '#3569c4', '#3c74cf', '#4680d8'],
    'lava': ['#b8300f', '#d6451a', '#ec6520', '#f88c2a', '#ffb53a'],
    'obsidian': ['#140f1f', '#1d152c', '#271c3a', '#33264b', '#463565'], 'obsidian_glint': '#7d68a8',
    'snow': ['#e4ecf2', '#edf3f7', '#f4f8fb', '#fbfdff'],
    'ice': ['#8fc3e8', '#9fcdee', '#b0d7f2', '#c4e2f6'],
    'magma': ['#2a1412', '#3a1b16', '#4a221a'], 'magma_glow': ['#e8641a', '#ffb040'],
    'bricks': ('#9b3f2f', '#a8492f', '#b45436', '#8c3628'), 'bricks_mortar': '#cfc3b2',
    'stone_brick': ('#7f8186', '#8a8c91', '#95979c'), 'stone_brick_mortar': '#5b5c60',
    'iron': ['#b9bcc2', '#c8cbd0', '#d6d9dd', '#e3e6e9'],
    'gold': ['#d6a21f', '#e4b22a', '#f0c23a', '#f8d35a'],
    'pillar': ['#d9d6cc', '#e2dfd6', '#ebe8e0', '#f3f1eb'],
    'ceramic': ('#e7e1d4', '#c8d5dc'),
    'spines': ['#7a2b2b', '#2b4d7a', '#2f6a3a', '#7a6a2b', '#5a2b7a', '#2b6a6a', '#8a4a20'],
    'tnt_red': ['#a3241c', '#b32b20', '#c13326'], 'tnt_label': '#ece4d2', 'tnt_mark': '#2a2a2a',
    'tnt_end': '#7a1a14', 'tnt_hole': '#3a1410', 'tnt_fuse': '#4a4a4a',
    'sponge': ['#c9b23a', '#d6bf45', '#e0ca52', '#ead65f'], 'sponge_hole': '#8f7c22',
    'glass_frame': '#d8eef5', 'glass_glint': '#ffffff',
    'ore_gold': ['#e0b02a', '#f6d35a'], 'ore_iron': ['#c9a184', '#e3c2a6'], 'ore_coal': ['#26262a', '#3a3a40'],
    'wools': {64: '#c93a3a', 65: '#e07a2a', 66: '#e8cf3a', 67: '#86c43a', 68: '#3fa046', 69: '#2f9c7c',
              70: '#3ab6b0', 71: '#3a9fd6', 72: '#3a64c8', 73: '#5a46b8', 74: '#8a44c0', 75: '#c046b4',
              76: '#e07aa8', 77: '#2a2a2e', 78: '#8a8a90', 79: '#eeeeea',
              80: '#f2b8c8', 81: '#2f5e2a', 82: '#6b4a2e', 83: '#22307a', 84: '#2ab5a0'},
    # round 8: the portal pane (a bluish-gold shimmer; gold edges)
    'pane': ['#34508f', '#4766ad', '#6f8cc8', '#a9b7d8', '#e9cf7a'], 'pane_alpha': 120,
    'pane_sparkle': '#fff2b0', 'pane_sparkles': 6,
    'pane_edge': ['#b8862a', '#d6a531', '#efc24a', '#f8d870'],
    'sprites': {
        'rose': S([
            '................', '................', '......rr........', '.....rRRr.......', '....rRrRRr......',
            '....rRRrRr......', '.....rRRr.......', '......rr........', '.......g........', '...ll..g........',
            '....lllg........', '.......g..ll....', '.......glll.....', '.......g........', '.......g........',
            '.......g........'], {'r': '#a8202f', 'R': '#d8394a', 'g': '#3c7a2a', 'l': '#56a03b'}),
        'dandelion': S([
            '................', '................', '................', '.......y........', '......yYy.......',
            '.....yYoYy......', '......yYy.......', '.......y........', '.......g........', '.......g..l.....',
            '...l...g.ll.....', '....ll.gl.......', '......lg........', '.......g........', '.......g........',
            '.......g........'], {'y': '#e8b923', 'Y': '#f7d64a', 'o': '#c98a14', 'g': '#3c7a2a', 'l': '#56a03b'}),
        'sapling': S([
            '................', '......ll........', '.....lLLl..l....', '....lLLLLllLl...', '...lLLlLLLLLl...',
            '....lLLLLLLl....', '..l..lLLLLl.....', '.lLl..lbLl......', '..lLl..b........', '...ll..b..ll....',
            '.......b.lLl....', '.......bll......', '.......b........', '......bb........', '.......b........',
            '.......b........'], {'l': '#3a7429', 'L': '#5aa03c', 'b': '#6a4a2a'}),
        'red_mushroom': S([
            '................', '................', '................', '................', '................',
            '......rrrr......', '....rrWrrWrr....', '...rWrrrrrrWr...', '...rrrrWrrrrr...', '....RRRRRRRR....',
            '.......ss.......', '.......ss.......', '.......ss.......', '......sSSs......', '................',
            '................'], {'r': '#c8322a', 'R': '#8c1f1a', 'W': '#f2ece0', 's': '#e9dfcb', 'S': '#cbbfa6'}),
        'brown_mushroom': S([
            '................', '................', '................', '................', '................',
            '................', '.....bbbbbb.....', '....bBbbbbBbb...', '...bbbbbbbbbbb..', '....DDDDDDDDD...',
            '.......ss.......', '.......ss.......', '.......ss.......', '......sSSs......', '................',
            '................'], {'b': '#9a6a44', 'B': '#b9875e', 'D': '#6b4529', 's': '#e9dfcb', 'S': '#cbbfa6'}),
        'rope': S(['.......ab.......' if y % 2 == 0 else '.......ba.......' for y in range(16)],
                  {'a': '#b89a64', 'b': '#8f744a'}),
        'fire': S([
            '................', '.......o........', '......oy........', '.....oyo...o....', '.....oYyo.oy....',
            '....oyYYo.oyo...', '...oyYWYyooYyo..', '...oyYWWYyoYYo..', '..ooyYWWWYyYyo..', '..oyYYWWWYYYyo..',
            '..oyYWWWWWYYyo..', '..oyYWWWWWWYyo..', '...oyYWWWWYyo...', '...ooyYYYYyoo...', '....ooyyyyoo....',
            '................'], {'o': '#c8411a', 'y': '#ef7d22', 'Y': '#f9b33a', 'W': '#fde68a'}),
        # round 8: the light block. Storybook: a torch (a stick with a wrapped grip and a flame)
        'light': S([
            '................', '.......y........', '.......Yo.......', '......oYYo......', '......yWWy......',
            '......oWWo......', '.......cc.......', '.......sS.......', '.......sS.......', '.......bB.......',
            '.......bB.......', '.......sS.......', '.......sS.......', '.......sS.......', '.......sS.......',
            '.......sS.......'], {'o': '#c8411a', 'y': '#ef7d22', 'Y': '#f9b33a', 'W': '#fde68a', 'c': '#ffcf6a',
                                  's': '#a87843', 'S': '#7a5031', 'b': '#5a3c26', 'B': '#45301e'}),
    },
}

# ======================================================================================
# Winter (round 8; working name, settled at the look review). Storybook with changes:
# winter at heart (snow on grass and leaves, frost, cold water, a lantern's warm glow),
# the holiday touches light (string lights on leaves, a wrapped-present TNT, candy-stripe wool).
# ======================================================================================
WINTER_CHANGES = {
    'grass': ['#d9e3ec', '#e3ebf2', '#ecf2f7', '#f3f7fb', '#fbfdff'], 'grass_blade': '#7da36a', 'grass_side_extra': 9,
    'frost': '#eef5fb', 'frost_sand': 22,
    'dirt': ['#4f3626', '#5b3f2c', '#684833', '#75523a', '#825c42'], 'dirt_dark': '#36231a', 'dirt_light': '#b9b4ac',
    'stone': ['#656a73', '#727882', '#7f858e', '#8b919a', '#9aa0a8'], 'cobble_mortar': '#454a52',
    'moss': ['#3a5a36', '#456840', '#53764b'],
    'sand': ['#d3cab5', '#dbd3c0', '#e3dccb', '#eae5d7', '#f1ede3'],
    'gravel': ['#77757a', '#86848a', '#949298', '#69686d', '#a09ea2', '#807c80'],
    'bark': ['#3d2e24', '#48382c', '#544234', '#604c3c'],
    'leaves': ['#1c4629', '#235232', '#2b5f3a', '#336b43', '#3e784d'],
    'leaf_snow': ['#dfe9f1', '#ecf3f8', '#ffffff'], 'leaf_snow_share': 0.13,
    'leaf_lights': ['#ff5d4f', '#ffd24f', '#62d06e', '#5fa9ff', '#ff8fcf'], 
    'water': ['#27508c', '#2c5a99', '#3365a5', '#3b70b0'],
    'glass_frost': '#e9f4fc', 'glass_glint': '#ffe4a8',
    'tnt_style': 'present',
    'present_paper': '#b3313a', 'present_dots': '#cf5058', 'present_ribbon': '#e9c33f', 'present_ribbon_dark': '#b8902c',
    'candy_wool': {80: ('#f4f1ea', '#d0333c')},
    # the portal pane: frost (pale blue-white, silver edges)
    'pane': ['#4f8cc4', '#6ea6d8', '#93c2e8', '#c4e0f5', '#f2f9ff'], 'pane_alpha': 120,
    'pane_sparkle': '#ffffff', 'pane_sparkles': 8,
    'pane_edge': ['#b4c8dc', '#cad9e8', '#e0ebf4', '#f6fafd'],
    'sprites': {
        # holly in place of the rose
        'rose': S([
            '................', '................', '................', '................', '......r.r.......',
            '.....rRrRr......', '......rRr.......', '...lLl.g.lLl....', '..lLLLlglLLLl...', '...lLLLgLLLl....',
            '..l.lLlglLl.l...', '.......g........', '.......g........', '.......g........', '.......g........',
            '.......g........'], {'r': '#a8202f', 'R': '#e03a44', 'l': '#1f4a24', 'L': '#2f6a34', 'g': '#3c5a2a'}),
        # a snowdrop in place of the dandelion
        'dandelion': S([
            '................', '................', '.......ggg......', '.......g..g.....', '.......g.wWw....',
            '.......g.WWW....', '.......gwWWWw...', '.......g.wpw....', '.......g........', '...l...g........',
            '....l..g..l.....', '.....l.g.l......', '......lgl.......', '.......g........', '.......g........',
            '.......g........'], {'g': '#3c7a2a', 'l': '#56a03b', 'w': '#dfe7ee', 'W': '#ffffff', 'p': '#7ab04a'}),
        # a small snowy fir in place of the sapling
        'sapling': S([
            '.......s........', '......sLs.......', '......lLl.......', '.....sLLLs......', '.....lLLLl......',
            '....sLLsLLs.....', '....lLLLLLl.....', '...sLLLsLLLs....', '...lLLLLLLLl....', '..sLLsLLLsLLs...',
            '..lLLLLLLLLLl...', '.lLLLLLLLLLLLl..', '.......b........', '.......b........', '.......b........',
            '......bbb.......'], {'l': '#1f4a2a', 'L': '#2e6a3a', 's': '#f4f8fb', 'b': '#5a3c26'}),
        'red_mushroom': S([
            '................', '................', '................', '................', '................',
            '......nnnn......', '....nnWnnWnn....', '...rWrrrrrrWr...', '...rrrrWrrrrr...', '....RRRRRRRR....',
            '.......ss.......', '.......ss.......', '.......ss.......', '......sSSs......', '................',
            '................'], {'r': '#c8322a', 'R': '#8c1f1a', 'W': '#f2ece0', 's': '#e9dfcb', 'S': '#cbbfa6',
                                 'n': '#f6f9fc'}),
        'brown_mushroom': S([
            '................', '................', '................', '................', '................',
            '................', '.....nnnnnn.....', '....bnnnnnnbb...', '...bbbbbbbbbbb..', '....DDDDDDDDD...',
            '.......ss.......', '.......ss.......', '.......ss.......', '......sSSs......', '................',
            '................'], {'b': '#9a6a44', 'B': '#b9875e', 'D': '#6b4529', 's': '#e9dfcb', 'S': '#cbbfa6',
                                 'n': '#f6f9fc'}),
        # the light block. Winter: a lantern (iron frame, warm glass, a ring on top, snow on its cap)
        'light': S([
            '................', '................', '.......kk.......', '......k..k......', '......k..k......',
            '.....nnnnnn.....', '....kKKKKKKk....', '....kgGWWGgk....', '....kgWFFWgk....', '....kGWFFWGk....',
            '....kgWFFWgk....', '....kgGWWGgk....', '....kggGGggk....', '....kKKKKKKk....', '.....kKKKKk.....',
            '.....k....k.....'], {'k': '#262a31', 'K': '#464d58', 'n': '#f3f7fb', 'g': '#e2913a', 'G': '#f4b955',
                                  'W': '#fddf88', 'F': '#fff5cf'}),
    },
}

# ======================================================================================
# Mandala (Mandala Blocks, stage 2; working name). Owner, Dec 8: quiet painted, with a touch of
# tilework on the built blocks only. Every colour comes from one small shared set (MANDALA_SET),
# so any block sits well beside any other; calm and low in contrast, few specks; water redrawn
# (calm, ripples with no direction: it is the Waterfall's face too, block 80 uses slot 14).
# ======================================================================================
MANDALA_SET = {
    # earth and stone: warm, close in tone
    'sand1': '#e4d0a4', 'sand2': '#e9d6ac', 'sand3': '#edddb5', 'sand4': '#f1e3bf',
    'sst1': '#d2b583', 'sst2': '#d9bd8b', 'sst3': '#dfc494', 'sst4': '#e5cb9d', 'sst_joint': '#c2a575',
    'stone1': '#8e8981', 'stone2': '#979289', 'stone3': '#a09b92', 'stone4': '#a9a49b', 'mortar': '#77726b',
    'cut1': '#a8a39a', 'cut2': '#b0aba2', 'cut3': '#b8b3aa', 'cut_joint': '#86817a',
    'dirt1': '#7c5c42', 'dirt2': '#856448', 'dirt3': '#8d6c4f', 'dirt4': '#957457',
    # plants: sage and jade
    'grass1': '#6f9752', 'grass2': '#779f58', 'grass3': '#7fa65f', 'grass4': '#87ad66', 'blade': '#9cbe78',
    'leaf1': '#4c7a45', 'leaf2': '#55854b', 'leaf3': '#5e8f52', 'leaf4': '#689959',
    'moss1': '#5f8550', 'moss2': '#6a8f58', 'moss3': '#759a61',
    'bark1': '#6a5440', 'bark2': '#735c46', 'bark3': '#7c654d', 'bark4': '#856e55',
    'wood1': '#b08a5c', 'wood2': '#b79163', 'wood3': '#be986a', 'wood4': '#c49f72', 'wood5': '#caa679',
    # water: a clear, calm blue-teal
    'water1': '#4a93b3', 'water2': '#5099b8', 'water3': '#579fbc', 'water4': '#5ea5c0', 'ripple': '#8cc3d6',
    # the dyed and glazed colours (wool slots)
    'terracotta': '#c0674c', 'apricot': '#d98e58', 'ochre': '#ddb95e', 'olive': '#a6b86a', 'sage': '#6e9c62',
    'jade': '#4f9a86', 'aqua': '#77bbb2', 'sky': '#62a3c2', 'blue': '#5a82b8', 'indigo': '#5d649f',
    'plum': '#7f679f', 'rose': '#a8648e', 'pink': '#d98fa6', 'charcoal': '#45434a', 'pebble': '#8e8c8f',
    'cream': '#efe9dc', 'blush': '#eec6c4', 'forest': '#456f4e', 'umber': '#7c5c42', 'deep': '#3e5680',
    'turquoise': '#55ad9f',
    # metals and light stone
    'brass1': '#bf9a4e', 'brass2': '#caa65a', 'brass3': '#d5b268', 'brass4': '#dfbf78',
    'iron1': '#b9b7b2', 'iron2': '#c4c2bd', 'iron3': '#cfcdc8', 'iron4': '#d9d7d2',
    'pil1': '#e3dccd', 'pil2': '#e8e2d4', 'pil3': '#ede8dc', 'pil4': '#f2eee4',
    'brick1': '#b86a4e', 'brick2': '#bf7254', 'brick3': '#c57a5b', 'brick4': '#b06348', 'brick_mortar': '#e6dac4',
}
_M = MANDALA_SET
MANDALA_CHANGES = {
    'calm': True, 'grass_blades': 3, 'dirt_specks': 3, 'leaf_holes': 0.10, 'crack': 0.93,
    'water_style': 'calm', 'wool_style': 'glaze', 'built': 'paving',
    'grass': [_M['grass1'], _M['grass2'], _M['grass3'], _M['grass4']], 'grass_blade': _M['blade'],
    'dirt': [_M['dirt1'], _M['dirt2'], _M['dirt3'], _M['dirt4']], 'dirt_dark': '#6e5039', 'dirt_light': '#a07f62',
    'stone': [_M['stone1'], _M['stone2'], _M['stone3'], _M['stone4']], 'cobble_mortar': _M['mortar'],
    'moss': [_M['moss1'], _M['moss2'], _M['moss3']],
    'sand': [_M['sand1'], _M['sand2'], _M['sand3'], _M['sand4']],
    'gravel': ['#9a948b', '#a39d94', '#aca69d', '#918b83', '#b2aba1', '#9c958b'],
    'wood': [_M['wood1'], _M['wood2'], _M['wood3'], _M['wood4'], _M['wood5']], 'wood_seam': '#8a6a45', 'wood_joint': '#9a7850',
    'bark': [_M['bark1'], _M['bark2'], _M['bark3'], _M['bark4']],
    'log_ring_light': _M['wood4'], 'log_ring_dark': _M['wood2'], 'log_heart': _M['wood1'],
    'leaves': [_M['leaf1'], _M['leaf2'], _M['leaf3'], _M['leaf4']],
    'water': [_M['water1'], _M['water2'], _M['water3'], _M['water4']], 'water_ripple': _M['ripple'],
    'water_ripples': 7, 'water_alpha_calm': 205,
    'snow': ['#eef1f2', '#f2f4f5', '#f6f8f8', '#fafbfb'],
    'ice': ['#a9d2e0', '#b3d8e4', '#bddee8', '#c7e4ec'],
    'bricks': (_M['brick1'], _M['brick2'], _M['brick3'], _M['brick4']), 'bricks_mortar': _M['brick_mortar'],
    'stone_brick_cut': [_M['cut1'], _M['cut2'], _M['cut3']], 'stone_brick_mortar': _M['cut_joint'],
    'sandstone_cut': [_M['sst1'], _M['sst2'], _M['sst3'], _M['sst4']], 'sandstone_joint': _M['sst_joint'],
    'iron': [_M['iron1'], _M['iron2'], _M['iron3'], _M['iron4']],
    'gold': [_M['brass1'], _M['brass2'], _M['brass3'], _M['brass4']],
    'pillar': [_M['pil1'], _M['pil2'], _M['pil3'], _M['pil4']], 'pillar_mark': _M['brass2'],
    'ceramic_tile': (_M['cream'], _M['jade'], _M['terracotta']),
    'wools': {64: _M['terracotta'], 65: _M['apricot'], 66: _M['ochre'], 67: _M['olive'], 68: _M['sage'],
              69: _M['jade'], 70: _M['aqua'], 71: _M['sky'], 72: _M['blue'], 73: _M['indigo'], 74: _M['plum'],
              75: _M['rose'], 76: _M['pink'], 77: _M['charcoal'], 78: _M['pebble'], 79: _M['cream'],
              80: _M['blush'], 81: _M['forest'], 82: _M['umber'], 83: _M['deep'], 84: _M['turquoise']},
    # the portal pane: pearl white with a faint gold edge
    'pane': ['#bdb8cc', '#cfcadb', '#e0dce8', '#eeebf2', '#ecd9a6'], 'pane_alpha': 115,
    'pane_sparkle': '#fff6dc', 'pane_sparkles': 5,
    'pane_edge': ['#b8975a', '#c9a865', '#d8b874', '#e4c789'],
    'sprites': {
        # the same shapes as Storybook's flowers, in softer colours
        'rose': S(STORYBOOK_BLOCKS['sprites']['rose']['rows'],
                  {'r': '#a8505a', 'R': '#cf6f74', 'g': '#4e7a42', 'l': '#6a9a58'}),
        'dandelion': S(STORYBOOK_BLOCKS['sprites']['dandelion']['rows'],
                       {'y': '#d9b24e', 'Y': '#ecca6a', 'o': '#bf8c3a', 'g': '#4e7a42', 'l': '#6a9a58'}),
        'sapling': S(STORYBOOK_BLOCKS['sprites']['sapling']['rows'], {'l': '#4c7a45', 'L': '#6a9a58', 'b': '#7c654d'}),
        # the light block. Mandala: a brass garden lamp on a slender post
        'light': S([
            '................', '.......kk.......', '.....kKKKKk.....', '....kKKKKKKk....', '.....bWWWWb.....',
            '.....bWFFWb.....', '.....bWFFWb.....', '.....bGWWGb.....', '.....bbbbbb.....', '.......bB.......',
            '.......bB.......', '.......bB.......', '.......bB.......', '.......bB.......', '......bbBB......',
            '.....bbbBBB.....'], {'k': '#6b5232', 'K': '#b8914a', 'b': '#8a6a3c', 'B': '#5e4728',
                                  'W': '#fbd98a', 'F': '#fff3cf', 'G': '#f0b85a'}),
    },
}



def _merge(base, changes):
    out = copy.deepcopy(base)
    for k, v in changes.items():
        if k == 'sprites':
            out['sprites'].update(copy.deepcopy(v))
        else:
            out[k] = copy.deepcopy(v)
    return out


THEMES = {
    'storybook': {
        # menus
        'button':        '#5d6f82', 'button_hover': '#7e97ad', 'button_off': '#3b4149',
        'button_edge':   '#26303a', 'hotbar':       '#2a3038', 'hotbar_slot': '#3c4550',
        'hotbar_edge':   '#151a20', 'select':       '#f3e3b0',
        # player skin
        'skin': '#e0b48c', 'skin_shade': '#c99a72', 'hair': '#4a3424', 'eyes': '#2b3a4a',
        'hat': '#d9772b', 'hat_band': '#b85f1f', 'jacket': '#2f8f86', 'jacket_shade': '#257067',
        'zip': '#d9d4c6', 'jeans': '#3d5a86', 'jeans_shade': '#304a70', 'boots': '#5a3c26',
        # weather and sky
        'cloud': '#ffffff', 'rain': '#c8dcff', 'snow': '#ffffff',
        # the blocks (make_terrain.py draws them)
        'blocks': STORYBOOK_BLOCKS,
        # the dates the published pack's files carry (version 5), so the zip rebuilds byte for byte
        'zip_dates': {'terrain.png': (2026, 12, 6, 17, 3, 4), 'gui.png': (2026, 12, 6, 17, 3, 4),
                      'gui_classic.png': (2026, 12, 6, 17, 3, 4), 'icons.png': (2026, 12, 6, 17, 3, 4),
                      'particles.png': (2026, 12, 6, 17, 3, 4), 'char.png': (2026, 12, 6, 17, 3, 4),
                      'clouds.png': (2026, 12, 6, 17, 3, 6), 'rain.png': (2026, 12, 6, 17, 3, 6),
                      'snow.png': (2026, 12, 6, 17, 3, 6), 'touch.png': (2026, 12, 6, 17, 3, 6),
                      'ART-LICENSE.txt': (2026, 12, 6, 17, 3, 6)},
    },
}
THEMES['winter'] = dict(THEMES['storybook'], **{
    # menus: a cooler slate, the same warm cream for the selection
    'button': '#4f6a86', 'button_hover': '#7a9cbc', 'button_off': '#363e48',
    'button_edge': '#1e2a36', 'hotbar': '#232c38', 'hotbar_slot': '#364454', 'select': '#f6e7c0',
    # the Builder in a red knitted hat with a white cuff (the rest as Storybook)
    'hat': '#b8323a', 'hat_band': '#f1ede4',
    'blocks': _merge(STORYBOOK_BLOCKS, WINTER_CHANGES),
    'zip_dates': {},
})
THEMES['mandala'] = dict(THEMES['storybook'], **{
    # menus, the Builder, weather and sky as Storybook's for now (look round 1 changes only the blocks)
    'blocks': _merge(STORYBOOK_BLOCKS, MANDALA_CHANGES),
    'zip_dates': {},
})
# ======================================================================================
# The animations (pack animations round, Dec 15; claude/blocks-pack-animations-plan.md, PA1, PA4, PA5).
# slot: the terrain.png slot that moves; frames; delay: ticks each frame is held after it is drawn (the game runs
# 20 ticks a second, so a frame shows for delay + 1 ticks: delay 4 = 0.25 s). The other numbers tune the drawing
# (make_anims.py says what each does). The first frame is always the still picture.
# ======================================================================================
ANIMS_WATER = {'kind': 'water', 'slot': 14, 'frames': 16, 'delay': 4, 'stir': 0.6, 'glint': 0.16, 'mark_drift': 1.4}
ANIMS_PANE = {'kind': 'pane', 'slot': 97, 'frames': 12, 'delay': 4, 'glow': 0.18, 'drift': 0.6, 'extra_specks': 5}
ANIMS_LAVA = {'kind': 'lava', 'slot': 30, 'frames': 16, 'delay': 5, 'stir': 0.7, 'bubbles': 4, 'bubble': 0.08}
ANIMS_FIRE = {'kind': 'flame', 'slot': 38, 'frames': 8, 'delay': 1, 'sprite': 'fire', 'ladder': ['o', 'y', 'Y', 'W'],
              'flicker': 0.7, 'warm': 0.2, 'climb': 1.0, 'sway': 1.0, 'sway_to': 7}
ANIMS_TORCH = {'kind': 'flame', 'slot': 96, 'frames': 8, 'delay': 2, 'sprite': 'light', 'ladder': ['o', 'y', 'Y', 'W'],
               'flicker': 0.5, 'warm': 0.25, 'climb': 1.0, 'sway': 1.0, 'sway_to': 4}
ANIMS_LANTERN = {'kind': 'glow', 'slot': 96, 'frames': 8, 'delay': 3, 'ladder': ['g', 'G', 'W', 'F'],
                 'breathe': 0.45, 'flicker': 0.2}
ANIMS_LAMP = {'kind': 'glow', 'slot': 96, 'frames': 8, 'delay': 3, 'ladder': ['G', 'W', 'F'],
              'breathe': 0.45, 'flicker': 0.2}
THEMES['storybook']['anims'] = [ANIMS_WATER, ANIMS_TORCH, ANIMS_PANE, ANIMS_LAVA, ANIMS_FIRE]
THEMES['winter']['anims'] = [ANIMS_WATER, ANIMS_LANTERN, ANIMS_PANE, ANIMS_LAVA, ANIMS_FIRE]
THEMES['mandala']['anims'] = [ANIMS_WATER, ANIMS_LAMP, ANIMS_PANE, ANIMS_LAVA, ANIMS_FIRE]
for _accent in make_dango.ACCENTS:      # Dango Blocks: menus, the Builder, weather and sky as Storybook's for now
    THEMES['dango-' + _accent] = dict(THEMES['storybook'], **{
        'blocks': make_dango.blocks(_accent, STORYBOOK_BLOCKS, _merge), 'zip_dates': {},
        'anims': [ANIMS_WATER, make_dango.ANIMS_SKEWER, ANIMS_PANE, ANIMS_LAVA, ANIMS_FIRE]})
ANIMS_ZIP_DATE = (2026, 12, 15, 0, 0, 0)   # the two animation files, in every pack

ZIP_DATE = (2026, 12, 7, 0, 0, 0)   # any pack without its own dates: one fixed date, so it rebuilds byte for byte

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    ROUND8 = '--no-round8' not in sys.argv
    ANIMS = ROUND8 and '--no-anims' not in sys.argv
    OUT = args[0] if args else '.'
    THEME_NAME = args[1] if len(args) > 1 else 'storybook'
    os.makedirs(OUT, exist_ok=True)
    TH = THEMES[THEME_NAME]
else:
    TH = THEMES['storybook']; OUT = '.'; ROUND8 = True; ANIMS = True; THEME_NAME = 'storybook'


def hexc(h, a=255):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)] + [a], dtype=np.float64)

def save(img, name):
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGBA').save(os.path.join(OUT, name))

def grain(h, w, seed, amount=0.06):
    r = np.random.default_rng(seed)
    cols = r.normal(0, amount, w)                        # faint vertical brushing
    return 1 + cols[None, :] + r.normal(0, amount / 3, (h, w))


# ---------- gui.png / gui_classic.png (256 x 256; the game reads the top half) ----------
def button(img, y, base, seed):
    h, w = 20, 200
    b = np.zeros((h, w, 4)); b[:] = hexc(base)
    b[..., :3] *= grain(h, w, seed, 0.022)[..., None]
    b[0, :, :3] *= 1.25; b[1, :, :3] *= 1.12               # light top edge
    b[-2, :, :3] *= 0.82; b[-1, :, :3] = hexc(TH['button_edge'])[:3]
    b[:, 0, :3] = hexc(TH['button_edge'])[:3]; b[:, -1, :3] = hexc(TH['button_edge'])[:3]
    b[0, :, :3] = np.minimum(b[0, :, :3], 255)
    img[y:y + h, 0:w] = b

def gui():
    img = np.zeros((256, 256, 4))
    # hotbar: 182 x 22, nine 20-px slots
    hb = np.zeros((22, 182, 4)); hb[:] = hexc(TH['hotbar'], 220)
    hb[0, :] = hb[-1, :] = hexc(TH['hotbar_edge']); hb[:, 0] = hb[:, -1] = hexc(TH['hotbar_edge'])
    for i in range(9):
        x = 1 + i * 20
        hb[3:19, x + 2:x + 18] = hexc(TH['hotbar_slot'], 140)
        hb[2, x + 2:x + 18] = hexc(TH['hotbar_edge'], 230); hb[2:19, x + 2] = hexc(TH['hotbar_edge'], 230)
        hb[19, x + 2:x + 19] = hexc(TH['hotbar_slot'], 255); hb[3:20, x + 18] = hexc(TH['hotbar_slot'], 255)
    img[0:22, 0:182] = hb
    # selected slot: 24 x 24 frame
    sel = np.zeros((24, 24, 4))
    for t in range(2):
        sel[t, :] = sel[-1 - t, :] = sel[:, t] = sel[:, -1 - t] = hexc(TH['select'])
    sel[2, 2:22] = sel[21, 2:22] = sel[2:22, 2] = sel[2:22, 21] = hexc(TH['hotbar_edge'], 200)
    img[22:46, 0:24] = sel
    # buttons: disabled at 46, normal at 66, hover at 86 (200 x 20 each)
    button(img, 46, TH['button_off'], 1)
    button(img, 66, TH['button'], 2)
    button(img, 86, TH['button_hover'], 3)
    img[86, 0:200, :3] = hexc(TH['select'])[:3]            # hover gets a warm top line
    save(img, 'gui.png'); save(img, 'gui_classic.png')


# ---------- icons.png (256 x 256; crosshair at 0,0, 15 x 15) ----------
def icons():
    img = np.zeros((256, 256, 4))
    c = hexc('#ffffff', 220); o = hexc('#000000', 110)
    for i in list(range(1, 6)) + list(range(9, 14)):
        img[7, i] = c; img[i, 7] = c
        img[6, i] = img[8, i] = o; img[i, 6] = img[i, 8] = o
    img[7, 7] = c
    save(img, 'icons.png')


# ---------- particles.png (128 x 128; rain drop at x 2..5, y 14..16) ----------
def particles():
    img = np.zeros((128, 128, 4))
    img[14:16, 3:4] = hexc(TH['rain'], 230); img[14:16, 2] = img[14:16, 4] = hexc(TH['rain'], 120)
    save(img, 'particles.png')


# ---------- char.png (64 x 32, the classic humanoid layout) ----------
def char():
    s = np.zeros((32, 64, 4))
    def box(x, y, w, h, col): s[y:y + h, x:x + w] = hexc(col)
    def face(x, y, w, h, top, mid, bottom=None, split=None):
        """fill a w x h face; optional colour bands from the top"""
        s[y:y + h, x:x + w] = hexc(mid)
        if top: s[y:y + top[0], x:x + w] = hexc(top[1])
        if bottom: s[y + h - bottom[0]:y + h, x:x + w] = hexc(bottom[1])

    # head (8x8x8): top 8,0  bottom 16,0  right 0,8  front 8,8  left 16,8  back 24,8
    box(8, 0, 8, 8, TH['hat']); box(16, 0, 8, 8, TH['skin_shade'])
    for x in (0, 8, 16, 24):
        face(x, 8, 8, 8, (3, TH['hat']), TH['skin'])
        s[11, x:x + 8] = hexc(TH['hat_band'])              # beanie cuff
    s[12, 0:8] = hexc(TH['hair']); s[12:15, 0:2] = hexc(TH['hair'])        # right side hair
    s[12, 16:24] = hexc(TH['hair']); s[12:15, 22:24] = hexc(TH['hair'])    # left side hair
    s[12:16, 24:32] = hexc(TH['hair'])                                     # back hair
    s[12, 8] = s[12, 15] = hexc(TH['hair'])
    s[13, 10] = s[13, 13] = hexc(TH['eyes'])                               # eyes
    s[14, 10] = s[14, 13] = hexc('#ffffff')
    s[15, 11:13] = hexc(TH['skin_shade'])                                  # small smile
    # body (8x12x4): top 20,16  bottom 28,16  right 16,20  front 20,20  left 28,20  back 32,20
    box(20, 16, 8, 4, TH['jacket']); box(28, 16, 8, 4, TH['jacket_shade'])
    box(16, 20, 4, 12, TH['jacket_shade']); box(28, 20, 4, 12, TH['jacket_shade'])
    box(20, 20, 8, 12, TH['jacket']); box(32, 20, 8, 12, TH['jacket'])
    s[20:32, 23:25] = hexc(TH['zip']) * np.array([1, 1, 1, 1]); s[20:32, 24] = hexc(TH['jacket_shade'])
    s[31, 20:28] = hexc(TH['jacket_shade']); s[20, 20:28] = hexc(TH['jacket_shade'])
    s[22:24, 21] = hexc(TH['zip']); s[22:24, 26] = hexc(TH['zip'])          # drawstrings
    # arms (4x12x4): top 44,16  bottom 48,16  right 40,20  front 44,20  left 48,20  back 52,20
    box(44, 16, 4, 4, TH['jacket']); box(48, 16, 4, 4, TH['skin'])
    for x in (40, 44, 48, 52):
        face(x, 20, 4, 12, None, TH['jacket'], (3, TH['skin']))
        s[28, x:x + 4] = hexc(TH['jacket_shade'])                           # cuff
    # legs (4x12x4): top 4,16  bottom 8,16  right 0,20  front 4,20  left 8,20  back 12,20
    box(4, 16, 4, 4, TH['jeans']); box(8, 16, 4, 4, TH['boots'])
    for x in (0, 4, 8, 12):
        face(x, 20, 4, 12, None, TH['jeans'], (3, TH['boots']))
        s[20:29, x + 3] = hexc(TH['jeans_shade'])
    save(s, 'char.png')


# ---------- weather and sky ----------
def value_noise(seed, cell, w, h):
    r = np.random.default_rng(seed)
    gx, gy = w // cell, h // cell
    g = r.random((gy, gx))
    ys, xs = np.mgrid[0:h, 0:w]
    x = xs / cell; y = ys / cell
    x0 = np.floor(x).astype(int) % gx; y0 = np.floor(y).astype(int) % gy
    fx = x - np.floor(x); fy = y - np.floor(y)
    x1 = (x0 + 1) % gx; y1 = (y0 + 1) % gy
    a = g[y0, x0] * (1 - fx) + g[y0, x1] * fx; b = g[y1, x0] * (1 - fx) + g[y1, x1] * fx
    return a * (1 - fy) + b * fy

def clouds():
    # speckled puffs, about a fifth of the sky (the game stretches each pixel a long way)
    v = 0.55 * value_noise(7, 32, 256, 256) + 0.25 * value_noise(8, 8, 256, 256) \
        + 0.20 * np.random.default_rng(11).random((256, 256))
    cut = np.quantile(v, 0.82)
    img = np.zeros((256, 256, 4)); img[..., :3] = hexc(TH['cloud'])[:3]
    img[..., 3] = np.where(v > cut, 255, 0)
    save(img, 'clouds.png')

def rain():
    r = np.random.default_rng(9)
    img = np.zeros((512, 128, 4)); img[..., :3] = hexc(TH['rain'])[:3]
    for _ in range(90):
        x = r.integers(0, 128); y = r.integers(0, 512); ln = r.integers(10, 26)
        for i in range(ln):
            img[(y + i) % 512, x, 3] = 70 * (1 - i / ln) + 20
    save(img, 'rain.png')

def snow():
    r = np.random.default_rng(10)
    img = np.zeros((256, 64, 4)); img[..., :3] = hexc(TH['snow'])[:3]
    for _ in range(70):
        x = r.integers(0, 63); y = r.integers(0, 255)
        img[y, x, 3] = 60
        if r.random() < .5: img[y, x + 1, 3] = img[y + 1, x, 3] = 45
    save(img, 'snow.png')


# ---------- touch.png (512 x 512; phones: the walking pad) ----------
# Two stacked halves, each a 90-degree wedge with its point at the top centre (the middle of the pad) and a
# chevron near the curved edge; the game draws each half four times, turned, to make the four-way pad.
# Top half: pressed. Bottom half: not pressed. Drawn 4x larger and shrunk, for smooth edges.
def touch():
    S = 4; N = 512 * S
    ys, xs = np.mgrid[0:N // 2, 0:N].astype(np.float64)
    def half(fill, rim, chev, chev_a):
        img = np.zeros((N // 2, N, 4))
        cx, cy, R = N / 2, 10 * S, 236 * S            # the point, and the radius
        dx, dy = xs - cx, ys - cy
        r = np.hypot(dx, dy); ang = np.degrees(np.arctan2(dx, dy))   # 0 = straight down, away from the point
        inside = (r < R) & (np.abs(ang) < 45) & (dy > 0)
        img[inside] = hexc(fill, 165)
        edge = inside & ((r > R - 7 * S) | (np.abs(ang) > 45 - 1.6 * 180 / np.pi * S * 4 / np.maximum(r, 1)))
        img[edge] = hexc(rim, 200)
        # the chevron: a "v" pointing away from the point (outwards), its tip at 84% of the radius
        tip, size, th = cy + R * 0.84, 34 * S, 8 * S
        v = (np.abs(np.abs(xs - cx) - (tip - ys)) < th) & (ys > tip - size) & (ys < tip + th * 0.5)
        img[v & inside] = hexc(chev, chev_a)
        return img
    top = half(TH['button_hover'], TH['select'], TH['select'], 255)      # pressed: lighter, cream chevron
    bottom = half(TH['button'], TH['button_edge'], '#f4f1ea', 235)       # not pressed: slate, white chevron
    big = np.concatenate([top, bottom], axis=0)
    im = Image.fromarray(np.clip(big, 0, 255).astype(np.uint8), 'RGBA').resize((512, 512), Image.LANCZOS)
    im.save(os.path.join(OUT, 'touch.png'))


# ---------- build ----------
def build():
    arr = make_terrain.build(TH['blocks'], round8=ROUND8)
    Image.fromarray(arr, 'RGBA').save(os.path.join(OUT, 'terrain.png'))
    print('wrote', os.path.join(OUT, 'terrain.png'))
    gui(); icons(); particles(); char(); clouds(); rain(); snow(); touch()
    files = ['terrain.png', 'gui.png', 'gui_classic.png', 'icons.png', 'particles.png', 'char.png',
             'clouds.png', 'rain.png', 'snow.png', 'touch.png']
    if ANIMS:
        png, txt = make_anims.build(TH['anims'], THEME_NAME)
        Image.fromarray(png, 'RGBA').save(os.path.join(OUT, 'animations.png'))
        with open(os.path.join(OUT, 'animations.txt'), 'w', newline='\n') as f:
            f.write(txt)
        files += ['animations.png', 'animations.txt']
    with open(os.path.join(OUT, 'ART-LICENSE.txt'), 'w') as f:
        f.write('Block sandbox texture pack (theme: %s)\n' % THEME_NAME +
                'Generated from code for this tile. Dedicated to the public domain under CC0 1.0:\n'
                'https://creativecommons.org/publicdomain/zero/1.0/\n')
    zpath = os.path.join(OUT, 'default.zip')
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in files + ['ART-LICENSE.txt']:
            date = ANIMS_ZIP_DATE if name.startswith('animations.') else TH['zip_dates'].get(name, ZIP_DATE)
            zi = zipfile.ZipInfo(name, date)
            zi.compress_type = zipfile.ZIP_DEFLATED; zi.external_attr = 0o100644 << 16; zi.create_system = 3
            with open(os.path.join(OUT, name), 'rb') as fh:
                z.writestr(zi, fh.read())
    print('wrote', zpath, os.path.getsize(zpath), 'bytes (%s)' % THEME_NAME)


# ---------- the Builders (building together, stage 2, BT12 and BT21) ----------
# Six Builders for a session, drawn as char.png is (the classic 64 x 32 layout), each with its own hat, cuff, jacket and
# boots. The first is the Storybook Builder exactly (char.png); the second wears Winter's red hat. They ship in the tile
# (make_tile.py --builders, static/builders.bin) and the page answers the game's skin requests with them: nothing from
# the network. Usage: python3 make_pack.py OUT_DIR --builders  (writes builder-1.png to builder-6.png; no pack)
BUILDERS = [
    {},                                                                     # 1 the Builder (Storybook's char.png)
    {'hat': '#b8323a', 'hat_band': '#f1ede4', 'jacket': '#2c4a7a', 'jacket_shade': '#223b62', 'boots': '#2d2a28'},
    {'hat': '#e0b030', 'hat_band': '#b58a1c', 'jacket': '#7a3f78', 'jacket_shade': '#62305f', 'boots': '#6b4a2e'},
    {'hat': '#4f8a3a', 'hat_band': '#3a6a2a', 'jacket': '#b5532e', 'jacket_shade': '#924225', 'boots': '#3d2a1e'},
    {'hat': '#3f6fb5', 'hat_band': '#e8e4d8', 'jacket': '#c79a2a', 'jacket_shade': '#a37e22', 'boots': '#4a3020'},
    {'hat': '#d9668f', 'hat_band': '#b24c72', 'jacket': '#5f6b78', 'jacket_shade': '#4b5560', 'boots': '#2f2a28'},
]

def builders():
    global TH
    base = TH
    for i, ov in enumerate(BUILDERS):
        TH = dict(THEMES['storybook'], **ov)
        char()
        os.replace(os.path.join(OUT, 'char.png'), os.path.join(OUT, 'builder-%d.png' % (i + 1)))
        print('wrote', os.path.join(OUT, 'builder-%d.png' % (i + 1)))
    TH = base


if __name__ == '__main__':
    if '--builders' in sys.argv: builders()
    else: build()
