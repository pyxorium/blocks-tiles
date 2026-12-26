"""Thunderbird Blocks: draws a pack's terrain atlas for ClassiCube (256x256, 16x16 tiles of 16 px).
Everything here is generated from code (seeded noise, palettes, a few hand-placed pixel shapes),
so the result can be released as CC0. Tile numbers follow ClassiCube's core block table (Block.c).

The drawing lives here; every colour, sprite and style choice lives in make_pack.py's THEMES table
(each theme's 'blocks' entry), so a theme name changes the blocks too.

Slots 0 to 86 are ClassiCube's own blocks. Round 8 adds a row of our own, after them:
  96  the light block's sprite (Storybook: a torch; Winter: a lantern)
  97  the portal pane's face
  98  the portal pane's edge (its narrow sides, top and bottom)

Mandala Blocks (stage 2) adds style switches a theme can set; each defaults to the drawing as before, so Storybook and
Winter come out byte for byte the same: 'calm' (smoother, softer noise), 'grass_blades', 'dirt_specks', 'leaf_holes',
'crack' (how dark stone's cracks are), 'water_style': 'calm' (soft ripples with no direction), 'wool_style': 'glaze',
and 'built': 'paving' (the built blocks as cut paving and tilework: stone brick, sandstone, ceramic, pillar).

Usage: python3 make_terrain.py OUT_DIR [theme] [--no-round8]   (writes OUT_DIR/terrain.png; default theme storybook)
Or from Python: make_terrain.build(THEMES[name]['blocks']) gives the atlas as an array.
"""
import sys, os
import numpy as np
from PIL import Image

T = 16
SLOT_LIGHT, SLOT_PANE, SLOT_PANE_EDGE = 96, 97, 98

atlas = None   # set by build()
P = None       # the theme's 'blocks' entry, set by build()


# ---------- helpers ----------
def rng(seed):
    return np.random.default_rng(seed)

def hexc(h, a=255):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)] + [a], dtype=np.float64)

def value_noise(seed, cell=4, size=T):
    """Smooth, tileable value noise in 0..1."""
    r = rng(seed)
    n = size // cell
    g = r.random((n, n))
    ys, xs = np.mgrid[0:size, 0:size] / cell
    x0 = np.floor(xs).astype(int); y0 = np.floor(ys).astype(int)
    fx = xs - x0; fy = ys - y0
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    x1 = (x0 + 1) % n; y1 = (y0 + 1) % n; x0 %= n; y0 %= n
    a = g[y0, x0] * (1 - fx) + g[y0, x1] * fx
    b = g[y1, x0] * (1 - fx) + g[y1, x1] * fx
    return a * (1 - fy) + b * fy

def mix_noise(seed, w=(0.55, 0.3, 0.15)):
    if P is not None and P.get('calm'):          # Mandala: smoother and softer, hardly any single-pixel speckle
        w = (0.6, 0.34, 0.06)
    v = w[0] * value_noise(seed, 8) + w[1] * value_noise(seed + 1, 4) + w[2] * rng(seed + 2).random((T, T))
    return (v - v.min()) / max(1e-6, v.max() - v.min())

def ramp(v, colors):
    """Map 0..1 values onto a list of hex colours (stepped, pixel-art style)."""
    cols = np.array([hexc(c) for c in colors])
    idx = np.clip((v * len(colors)).astype(int), 0, len(colors) - 1)
    return cols[idx]

def put(n, img):
    tx, ty = n % 16, n // 16
    atlas[ty * T:(ty + 1) * T, tx * T:(tx + 1) * T] = np.clip(img, 0, 255).astype(np.uint8)

def get(n):
    tx, ty = n % 16, n // 16
    return atlas[ty * T:(ty + 1) * T, tx * T:(tx + 1) * T].astype(np.float64).copy()

def shade(img, f):
    out = img.copy(); out[..., :3] *= f; return out

def bevel(img, light=1.18, dark=0.78, w=1):
    out = img.copy()
    out[:w, :, :3] *= light; out[:, :w, :3] *= light
    out[-w:, :, :3] *= dark; out[:, -w:, :3] *= dark
    return out

def pix(img, pts, col):
    c = hexc(col) if isinstance(col, str) else col
    for x, y in pts:
        if 0 <= x < T and 0 <= y < T: img[y, x] = c

def sprite_from(rows, palette):
    """rows: 16 strings of 16 chars; '.' = transparent; other chars index palette
    (a palette value is '#rrggbb' or ('#rrggbb', alpha))."""
    img = np.zeros((T, T, 4))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.':
                c = palette[ch]
                img[y, x] = hexc(c) if isinstance(c, str) else hexc(*c)
    return img

def sprite(name):
    s = P['sprites'][name]
    return sprite_from(s['rows'], s['palette'])

def voronoi(seed, count, size=T):
    r = rng(seed)
    pts = r.random((count, 2)) * size
    ys, xs = np.mgrid[0:size, 0:size] + 0.5
    best = np.full((size, size), 1e9); second = np.full((size, size), 1e9); owner = np.zeros((size, size), int)
    for i, (px, py) in enumerate(pts):
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                d = np.hypot(xs - px - ox, ys - py - oy)
                closer = d < best
                second = np.where(closer, best, np.minimum(second, d))
                owner = np.where(closer, i, owner)
                best = np.where(closer, d, best)
    return owner, second - best   # cell id, distance to the edge

def frost(img, seed, amount, color, rows=None):
    """Winter touches: a sprinkle of frost pixels (amount = how many), optionally only in the top rows."""
    if not amount: return img
    r = rng(seed + 900)
    for _ in range(amount):
        x = int(r.integers(0, T)); y = int(r.integers(0, rows if rows else T))
        if img[y, x, 3] > 0: img[y, x, :3] = hexc(color)[:3]
    return img


# ---------- natural blocks ----------
def grass_top(seed=1):
    v = mix_noise(seed)
    img = ramp(v, P['grass'])
    r = rng(seed + 9)
    for _ in range(P.get('grass_blades', 10)):   # a few lighter blades (Winter: grass peeking through the snow)
        x, y = r.integers(0, T, 2); img[y, x, :3] = hexc(P['grass_blade'])[:3]
    return img

def dirt(seed=2):
    img = ramp(mix_noise(seed), P['dirt'])
    r = rng(seed + 5)
    for _ in range(P.get('dirt_specks', 9)):
        x, y = r.integers(0, T, 2)
        img[y, x, :3] = hexc(P['dirt_dark'])[:3] if r.random() < .6 else hexc(P['dirt_light'])[:3]
    return img

def grass_side(seed=3):
    img = dirt(seed + 40)
    top = grass_top(seed + 41)
    r = rng(seed)
    extra = P.get('grass_side_extra', 0)
    for x in range(T):
        depth = 3 + int(r.integers(0, 3)) + (1 if r.random() < .25 else 0) + extra
        img[:depth, x] = top[:depth, x]
        img[depth - 1, x, :3] *= 0.85
    return img

def stone(seed=4):
    img = ramp(mix_noise(seed), P['stone'])
    owner, edge = voronoi(seed + 3, 6)
    img[edge < 0.55, :3] *= P.get('crack', 0.82)   # faint cracks between rock bodies
    return img

def cobble(seed=5, moss=False):
    owner, edge = voronoi(seed, 9)
    r = rng(seed + 1)
    tone = r.uniform(0.85, 1.12, 9)
    v = mix_noise(seed + 2, (0.3, 0.4, 0.3))
    img = ramp(v * 0.6 + 0.2, P['stone'])
    img[..., :3] *= tone[owner][..., None]
    ys, xs = np.mgrid[0:T, 0:T]
    img[edge < 1.0, :3] = hexc(P['cobble_mortar'])[:3]
    hl = (edge >= 1.0) & (edge < 1.8)
    img[hl, :3] *= 1.08
    if moss:
        m = value_noise(seed + 7, 4) > 0.64
        g = ramp(mix_noise(seed + 8), P['moss'])
        img[m] = g[m]
    return img

def bedrock(seed=6):
    v = mix_noise(seed, (0.2, 0.4, 0.4))
    return ramp(v, P['bedrock'])

def sand(seed=7):
    img = ramp(mix_noise(seed, (0.3, 0.3, 0.4)), P['sand'])
    return img

def gravel(seed=8):
    owner, edge = voronoi(seed, 14)
    r = rng(seed + 1)
    cols = np.array([hexc(c) for c in P['gravel']])
    img = cols[r.integers(0, len(cols), 14)][owner]
    img[edge < 0.7, :3] *= 0.7
    return img

def log_side(seed=9):
    img = np.zeros((T, T, 4))
    r = rng(seed)
    bark = P['bark']
    col_tone = r.integers(0, len(bark), T)
    for x in range(T):
        for y in range(T):
            k = (col_tone[x] + (1 if value_noise(seed + 2, 4)[y, x] > 0.6 else 0)) % len(bark)
            img[y, x] = hexc(bark[k])
    for x in range(0, T, 4):   # deeper grooves
        img[:, x, :3] *= 0.8
    return img

def log_top(seed=10):
    ys, xs = np.mgrid[0:T, 0:T] + 0.5
    d = np.hypot(xs - 8, ys - 8) + value_noise(seed, 4) * 1.2
    rings = (np.floor(d) % 2 == 0)
    img = np.where(rings[..., None], hexc(P['log_ring_light']), hexc(P['log_ring_dark']))
    img = img.astype(np.float64)
    edge = (xs < 1) | (ys < 1) | (xs > 15) | (ys > 15)
    img[edge] = hexc(P['bark'][1])
    img[(d < 1.6)] = hexc(P['log_heart'])
    return img

def leaves(seed=11):
    img = ramp(mix_noise(seed, (0.3, 0.3, 0.4)), P['leaves'])
    r = rng(seed + 3)
    holes = r.random((T, T)) < P.get('leaf_holes', 0.16)
    img[holes, 3] = 0
    if P.get('leaf_snow'):            # Winter: snow caught here and there on the leaves
        s = (rng(seed + 60).random((T, T)) < P.get('leaf_snow_share', 0.13)) & ~holes
        img[s] = ramp(mix_noise(seed + 61), P['leaf_snow'])[s]
    if P.get('leaf_lights'):          # Winter: string lights, spread evenly (one per cell of a 3 x 3 grid)
        r2 = rng(seed + 70)
        cols = P['leaf_lights']
        for i in range(9):
            gx, gy = i % 3, i // 3
            x = 1 + gx * 5 + int(r2.integers(0, 4)); y = 1 + gy * 5 + int(r2.integers(0, 3))
            c = hexc(cols[i % len(cols)])
            img[y, x] = c
            img[y + 1, x] = c * np.array([0.7, 0.7, 0.7, 1])
    return img

def planks(seed=12):
    img = np.zeros((T, T, 4))
    r = rng(seed)
    for b in range(4):
        tone = r.uniform(0.9, 1.08)
        grain = mix_noise(seed + b * 7, (0.1, 0.2, 0.7))
        for y in range(b * 4, b * 4 + 4):
            for x in range(T):
                img[y, x] = ramp(np.array([[0.35 + 0.3 * grain[y, x]]]), P['wood'])[0, 0]
                img[y, x, :3] *= tone
        img[b * 4 + 3, :, :3] = hexc(P['wood_seam'])[:3]          # seam under each board
        cut = (b * 5 + 3) % 12 + 2                                 # a butt joint per board
        img[b * 4:b * 4 + 3, cut, :3] = hexc(P['wood_joint'])[:3]
    return img

def water(seed=13):
    if P.get('water_style') == 'calm':
        return calm_water(seed)
    v = mix_noise(seed)
    return ramp(v, P['water']) * np.array([1, 1, 1, P.get('water_alpha', 0.75)])

def lava(seed=14):
    v = mix_noise(seed)
    return ramp(v, P['lava'])

def ore(seed, dots, base=None):
    img = stone(seed) if base is None else base.copy()
    r = rng(seed + 50)
    for _ in range(5):
        cx, cy = r.integers(2, 14, 2)
        for dx, dy in [(0, 0), (1, 0), (0, 1), (1, 1), (-1, 0), (0, -1)][: r.integers(3, 7)]:
            x, y = cx + dx, cy + dy
            img[y, x] = hexc(dots[(dx + dy) % len(dots)])
        img[cy, cx] = hexc(dots[-1])
    return img

def obsidian(seed=15):
    v = mix_noise(seed, (0.4, 0.3, 0.3))
    img = ramp(v, P['obsidian'])
    r = rng(seed + 1)
    for _ in range(6):
        x, y = r.integers(0, T, 2); img[y, x] = hexc(P['obsidian_glint'])
    return img

def snow(seed=16):
    return ramp(mix_noise(seed, (0.3, 0.3, 0.4)), P['snow'])

def ice(seed=17):
    img = ramp(mix_noise(seed), P['ice'])
    img[..., 3] = 190
    for i in range(3, 13):   # a diagonal glint
        img[i, 15 - i, :3] = 235
    return img

def magma(seed=18):
    owner, edge = voronoi(seed, 7)
    img = ramp(mix_noise(seed + 1), P['magma'])
    img[edge < 0.7] = hexc(P['magma_glow'][0])
    img[edge < 0.3] = hexc(P['magma_glow'][1])
    return img


# ---------- built blocks ----------
def bricks(seed, colors, mortar, h=4, w=8):
    img = np.zeros((T, T, 4)); img[:] = hexc(mortar)
    r = rng(seed)
    for row in range(T // h):
        off = (w // 2) * (row % 2)
        for col in range(-1, T // w + 1):
            x0 = col * w + off; c = hexc(colors[r.integers(0, len(colors))])
            for y in range(row * h, row * h + h - 1):
                for x in range(x0, x0 + w - 1):
                    if 0 <= x < T:
                        img[y, x] = c * np.array([r.uniform(.94, 1.06)] * 3 + [1])
    return img

def smooth_stone_top(seed=20):
    img = ramp(mix_noise(seed, (0.5, 0.3, 0.2)) * 0.5 + 0.35, P['stone'])
    return bevel(img, 1.12, 0.8)

def slab_side(seed=21):
    img = smooth_stone_top(seed)
    img[7, :, :3] *= 0.72; img[8, :, :3] *= 1.1
    return img

def metal(base, seed, kind):
    v = mix_noise(seed, (0.6, 0.3, 0.1)) * 0.35 + 0.45
    img = ramp(v, base)
    img = bevel(img, 1.15, 0.75)
    if kind == 'side':
        img[7, 1:15, :3] *= 0.8; img[8, 1:15, :3] *= 1.1
    if kind == 'bottom':
        img[1:15, 1:15, :3] *= 0.9
    return img

def sandstone(seed, kind):
    img = sand(seed)
    if kind == 'top':
        img = bevel(img, 1.06, 0.88)
    elif kind == 'side':
        for y in (3, 4, 10, 11):
            img[y, :, :3] *= 0.9 if y in (4, 11) else 1.05
        img[13:, :, :3] *= 0.93
    else:
        img[..., :3] *= 0.95
    return img

def pillar(seed, kind):
    img = ramp(mix_noise(seed, (0.5, 0.3, 0.2)) * 0.6 + 0.3, P['pillar'])
    if kind == 'side':
        for x in (3, 7, 11):
            img[:, x, :3] *= 0.85; img[:, x + 1, :3] *= 1.04
        img[0, :, :3] *= 0.85; img[15, :, :3] *= 0.85
    else:
        img = bevel(img, 1.05, 0.82, 2)
        img[6:10, 6:10, :3] *= 0.92
    return img

def stone_brick(seed=22):
    return bricks(seed, P['stone_brick'], P['stone_brick_mortar'], h=8, w=16)

def crate(seed=23):
    img = planks(seed)
    frame = hexc(P['wood_joint'])
    img[0, :] = frame; img[15, :] = frame; img[:, 0] = frame; img[:, 15] = frame
    img[1, :] = frame; img[14, :] = frame; img[:, 1] = frame; img[:, 14] = frame
    for i in range(2, 14):
        img[i, i] = frame; img[i, 15 - i] = frame
    return img

def ceramic(seed=24):
    img = np.zeros((T, T, 4)); r = rng(seed)
    a, b = P['ceramic']
    for by in range(0, T, 4):
        for bx in range(0, T, 4):
            c = hexc(a) if (bx + by) // 4 % 2 == 0 else hexc(b)
            img[by:by + 4, bx:bx + 4] = c
            img[by + 3, bx:bx + 4, :3] *= 0.85; img[by:by + 4, bx + 3, :3] *= 0.85
    return img

def bookshelf(seed=25):
    img = planks(seed)
    r = rng(seed)
    spines = P['spines']
    for shelf_y in (1, 9):
        x = 1
        while x < 15:
            w = int(r.integers(1, 3)); h = int(r.integers(5, 7))
            c = hexc(spines[r.integers(0, len(spines))])
            for xx in range(x, min(15, x + w)):
                img[shelf_y + (6 - h):shelf_y + 6, xx] = c
                img[shelf_y + (6 - h), xx, :3] *= 1.2
            x += w
            if r.random() < 0.15: x += 1
        img[shelf_y + 6, :] = hexc(P['wood_seam'])
    return img

def tnt(kind):
    if P.get('tnt_style') == 'present':
        return present(kind)
    red = P['tnt_red']
    if kind == 'side':
        img = np.zeros((T, T, 4))
        for x in range(T):
            img[:, x] = hexc(red[(x // 2) % 3])
            if x % 4 == 3: img[:, x, :3] *= 0.8
        img[5:11, :] = hexc(P['tnt_label'])
        img[5, :, :3] *= 0.85; img[10, :, :3] *= 0.85
        # a small, simple bolt mark instead of lettering
        pix(img, [(9, 6), (8, 7), (7, 7), (8, 8), (7, 9), (6, 9)], P['tnt_mark'])
        pix(img, [(10, 6), (9, 7)], P['tnt_mark'])
        return img
    img = np.zeros((T, T, 4)); img[:] = hexc(P['tnt_end'])
    for cy in (4, 11):
        for cx in (4, 11):
            for y in range(cy - 3, cy + 3):
                for x in range(cx - 3, cx + 3):
                    if (x - cx + .5) ** 2 + (y - cy + .5) ** 2 < 8.5: img[y, x] = hexc(red[1])
            img[cy - 1:cy + 1, cx - 1:cx + 1] = hexc(P['tnt_hole'])
    if kind == 'top':
        pix(img, [(7, 7), (8, 8), (8, 7), (7, 8)], P['tnt_label']); pix(img, [(8, 6), (9, 5)], P['tnt_fuse'])
    return img

def present(kind, seed=27):
    """Winter: TNT wrapped as a present (paper with a faint pattern, a ribbon crossing, a bow on top)."""
    paper, dots, ribbon, ribbon_dark = P['present_paper'], P['present_dots'], P['present_ribbon'], P['present_ribbon_dark']
    img = np.zeros((T, T, 4)); img[:] = hexc(paper)
    v = mix_noise(seed, (0.2, 0.3, 0.5))
    img[..., :3] *= (0.93 + 0.1 * v)[..., None]
    for y in range(1, T, 4):                      # a small dotted pattern on the paper
        for x in range(1 + (y // 4 % 2) * 2, T, 4):
            img[y, x] = hexc(dots)
    if kind == 'side':
        img[:, 7:9] = hexc(ribbon); img[:, 9] = hexc(ribbon_dark)
    else:
        img[:, 7:9] = hexc(ribbon); img[7:9, :] = hexc(ribbon)
        img[:, 9] = hexc(ribbon_dark); img[9, :] = hexc(ribbon_dark)
        if kind == 'top':                          # the bow: two loops
            pix(img, [(5, 5), (6, 5), (4, 6), (6, 6), (5, 7), (6, 7), (9, 5), (10, 5), (9, 6), (11, 6), (9, 7), (10, 7)], ribbon)
            pix(img, [(5, 6), (10, 6)], ribbon_dark)
            pix(img, [(7, 7), (8, 7), (7, 8), (8, 8)], ribbon_dark)
    return img

def sponge(seed=26):
    img = ramp(mix_noise(seed), P['sponge'])
    r = rng(seed + 1)
    for _ in range(14):
        x, y = r.integers(0, T, 2); img[y, x] = hexc(P['sponge_hole']);
        if x + 1 < T: img[y, x + 1, :3] *= 0.85
    return img

def glass():
    img = np.zeros((T, T, 4))
    f = hexc(P['glass_frame'])
    img[0, :] = f; img[15, :] = f; img[:, 0] = f; img[:, 15] = f
    img[0, :, 3] = img[15, :, 3] = img[:, 0, 3] = img[:, 15, 3] = 255
    if P.get('glass_frost'):                       # Winter: frost creeping in from the corners, a warm glint
        fr = P['glass_frost']
        for (cx, cy) in ((1, 1), (14, 14), (1, 14), (14, 1)):
            for y in range(1, 15):
                for x in range(1, 15):
                    d = abs(x - cx) + abs(y - cy)
                    if d <= 2 or (d == 3 and (x + y) % 2 == 0):
                        img[y, x] = hexc(fr, 150 if d <= 1 else 90)
    for i in range(3):
        pix(img, [(3 + i, 5 - i), (4 + i, 5 - i)], hexc(P['glass_glint'], 200))
    pix(img, [(10, 12), (11, 11), (12, 10)], hexc(P['glass_glint'], 160))
    return img

def wool(color, seed):
    if P.get('wool_style') == 'glaze':
        return glazed(color, seed)
    c = hexc(color)
    v = mix_noise(seed, (0.2, 0.3, 0.5))
    img = np.zeros((T, T, 4)); img[:] = c
    img[..., :3] *= (0.9 + 0.16 * v)[..., None]
    ys, xs = np.mgrid[0:T, 0:T]
    weave = ((xs + ys) % 4 == 0) | ((xs - ys) % 4 == 0)
    img[weave, :3] *= 0.93
    return img

def candy_wool(colors, seed):
    """Winter: candy-stripe wool (diagonal bands, the wool's weave kept)."""
    img = wool(colors[0], seed)
    ys, xs = np.mgrid[0:T, 0:T]
    band = ((xs + ys) // 4) % 2 == 1
    other = wool(colors[1], seed + 1)
    img[band] = other[band]
    return img


# ---------- Mandala Blocks (stage 2): calm water, glazed colours, paving and tilework ----------
def calm_water(seed=13):
    """Still water and a waterfall's face alike: soft, low-contrast patches and a few short ripple marks turned every
    which way (round, not in rows), so the same picture reads as a lake from above and as falling water on a fall."""
    v = value_noise(seed, 8) * 0.6 + value_noise(seed + 1, 4) * 0.4
    img = ramp((v - v.min()) / max(1e-6, v.max() - v.min()), P['water'])
    r = rng(seed + 7)
    marks = [[(0, 0), (1, 0), (2, 1)], [(0, 1), (1, 0), (2, 0)], [(0, 0), (1, 1), (1, 2)], [(1, 0), (0, 1), (0, 2)]]
    for i in range(P.get('water_ripples', 7)):
        m = marks[i % len(marks)]
        x0, y0 = int(r.integers(0, T)), int(r.integers(0, T))
        for dx, dy in m:
            img[(y0 + dy) % T, (x0 + dx) % T, :3] = hexc(P['water_ripple'])[:3]
    img[..., 3] = P.get('water_alpha_calm', 200)
    return img

def glazed(color, seed):
    """Mandala's colour blocks: a smooth dyed or glazed surface, a gentle wash of tone and the faintest weave."""
    c = hexc(color)
    v = value_noise(seed, 8) * 0.7 + value_noise(seed + 1, 4) * 0.3
    img = np.zeros((T, T, 4)); img[:] = c
    img[..., :3] *= (0.95 + 0.08 * v)[..., None]
    ys, xs = np.mgrid[0:T, 0:T]
    img[((xs + ys) % 4 == 0) & ((xs - ys) % 8 == 0), :3] *= 0.96
    return img

def slabs(seed, colors, joint, size=8, offset=False, h=None, bevel_px=True):
    """Cut paving: slabs of size x h with a thin joint, each a slightly different tone, softly lit at the top left.
    offset staggers alternate courses (ashlar on a wall)."""
    h = h or size
    v = mix_noise(seed, (0.6, 0.3, 0.1))
    img = ramp(v * 0.5 + 0.25, colors)
    r = rng(seed + 3)
    for row in range(T // h):
        off = (size // 2) * (row % 2) if offset else 0
        for col in range(-1, T // size + 1):
            t = r.uniform(0.95, 1.05)
            x0, y0 = col * size + off, row * h
            for y in range(y0, y0 + h):
                for x in range(x0, x0 + size):
                    if 0 <= x < T:
                        img[y, x, :3] *= t
                        if bevel_px and (y == y0 or x == x0): img[y, x, :3] *= 1.05
            for y in range(y0, y0 + h):
                if 0 <= x0 + size - 1 < T: img[y, x0 + size - 1, :3] = hexc(joint)[:3]
            img[y0 + h - 1, max(0, x0):max(0, min(T, x0 + size)), :3] = hexc(joint)[:3]
    return img

def tile_lattice(seed=24):
    """Ceramic as tilework: a glazed ground crossed by a lattice of diamonds that runs on from block to block, a small
    four-petal mark where the lines meet and a dot in each diamond's heart."""
    ground, line, dot = P['ceramic_tile']
    img = glazed(ground, seed)
    ys, xs = np.mgrid[0:T, 0:T]
    d = np.abs(xs - 7.5) + np.abs(ys - 7.5)
    img[(d > 7.0) & (d <= 8.0)] = hexc(line)
    img[(d > 8.0) & (d <= 8.6)] = hexc(line) * np.array([0.9, 0.9, 0.9, 1])
    pix(img, [(7, 7), (8, 7), (7, 8), (8, 8)], dot)
    for (cx, cy) in ((0, 0), (15, 0), (0, 15), (15, 15)):
        pix(img, [(cx, cy)], dot)
    pix(img, [(7, 0), (8, 0), (7, 15), (8, 15), (0, 7), (0, 8), (15, 7), (15, 8)], dot)
    return img

def paving_sandstone(kind, seed):
    cols, joint = P['sandstone_cut'], P['sandstone_joint']
    if kind == 'top':
        return slabs(seed, cols, joint, size=8)
    if kind == 'side':                              # soft layered bands: a canyon's rock and a dressed wall alike
        img = ramp(mix_noise(seed) * 0.4 + 0.3, cols)
        for band, f in enumerate((1.03, 0.97, 1.01, 0.95)):
            img[band * 4:band * 4 + 4, :, :3] *= f
            img[band * 4 + 3, :, :3] *= 0.96
        img[7, 5, :3] *= 0.93; img[15, 12, :3] *= 0.93    # a faint joint now and then
        return img
    img = ramp(mix_noise(seed) * 0.4 + 0.3, cols); return img

def paving_pillar(kind, seed):
    img = ramp(mix_noise(seed, (0.5, 0.3, 0.2)) * 0.5 + 0.3, P['pillar'])
    if kind == 'side':
        for x in (2, 6, 10, 14):                    # soft flutes
            img[1:15, x, :3] *= 0.9; img[1:15, x + 1 if x < 15 else x, :3] *= 1.03
        img[0, :, :3] *= 0.86; img[15, :, :3] *= 0.86; img[1, :, :3] *= 1.04
    else:
        img = bevel(img, 1.04, 0.86, 1)
        ys, xs = np.mgrid[0:T, 0:T]
        d = np.maximum(np.abs(xs - 7.5), np.abs(ys - 7.5))
        img[(d > 4.5) & (d < 5.6), :3] *= 0.9      # a ring
        pix(img, [(7, 7), (8, 8), (7, 8), (8, 7)], P['pillar_mark'])
    return img


# ---------- our own blocks (round 8): the light block and the portal pane ----------
def pane_face(seed=28):
    """The portal pane: a translucent shimmer with soft diagonal light, brighter in the middle."""
    v = mix_noise(seed, (0.5, 0.35, 0.15))
    ys, xs = np.mgrid[0:T, 0:T] + 0.5
    glow = 1 - np.hypot(xs - 8, ys - 8) / 11.5
    wave = 0.5 + 0.5 * np.sin((xs + ys) * 0.7 + v * 3.0)
    img = ramp(np.clip(0.45 * v + 0.35 * wave + 0.3 * glow - 0.1, 0, 1), P['pane'])
    img[..., 3] = np.clip(P['pane_alpha'] + 40 * glow, 0, 255)
    r = rng(seed + 5)
    for _ in range(P.get('pane_sparkles', 6)):
        x, y = r.integers(1, T - 1, 2); img[y, x] = hexc(P['pane_sparkle'], 235)
    return img

def pane_edge(seed=29):
    """The pane's narrow sides (and top and bottom): a bright line, as if light were caught in the edge."""
    img = ramp(mix_noise(seed, (0.3, 0.3, 0.4)) * 0.5 + 0.4, P['pane_edge'])
    img[..., 3] = 230
    return img


# ---------- place every tile ----------
def build(blocks, round8=True):
    """Draw the whole atlas for one theme's 'blocks' entry; returns a 256x256x4 uint8 array.
    round8=False leaves out slots 96 to 98 (Storybook then gives version 5's terrain.png byte for byte)."""
    global atlas, P
    P = blocks
    atlas = np.zeros((256, 256, 4), dtype=np.uint8)   # transparent by default
    put(0, frost(grass_top(), 101, P.get('frost_grass', 0), P.get('frost', '#ffffff')))
    put(1, stone()); put(2, dirt()); put(3, grass_side())
    put(4, planks()); put(5, slab_side()); put(6, smooth_stone_top())
    put(7, bricks(19, P['bricks'], P['bricks_mortar']))
    put(8, tnt('side')); put(9, tnt('top')); put(10, tnt('bottom')); put(11, sprite('rope'))
    put(12, sprite('rose')); put(13, sprite('dandelion')); put(14, water()); put(15, sprite('sapling'))
    put(16, cobble()); put(17, bedrock()); put(18, frost(sand(), 118, P.get('frost_sand', 0), P.get('frost', '#ffffff')))
    put(19, gravel())
    put(20, log_side()); put(21, log_top()); put(22, leaves())
    put(23, metal(P['iron'], 30, 'top')); put(39, metal(P['iron'], 31, 'side')); put(55, metal(P['iron'], 32, 'bottom'))
    put(24, metal(P['gold'], 33, 'top')); put(40, metal(P['gold'], 34, 'side')); put(56, metal(P['gold'], 35, 'bottom'))
    if P.get('built') == 'paving':                 # Mandala: the built blocks as cut paving and tilework
        put(25, paving_sandstone('top', 36)); put(41, paving_sandstone('side', 37)); put(57, paving_sandstone('bottom', 38))
        put(26, paving_pillar('top', 39)); put(42, paving_pillar('side', 40)); put(58, paving_pillar('bottom', 41))
    else:
        put(25, sandstone(36, 'top')); put(41, sandstone(37, 'side')); put(57, sandstone(38, 'bottom'))
        put(26, pillar(39, 'top')); put(42, pillar(40, 'side')); put(58, pillar(41, 'bottom'))
    put(28, sprite('red_mushroom')); put(29, sprite('brown_mushroom')); put(30, lava())
    put(32, ore(42, P['ore_gold'])); put(33, ore(43, P['ore_iron']))
    put(34, ore(44, P['ore_coal'])); put(35, bookshelf()); put(36, cobble(45, moss=True))
    put(37, obsidian()); put(38, sprite('fire'))
    put(48, sponge()); put(49, glass()); put(50, snow()); put(51, ice())
    if P.get('built') == 'paving':
        put(52, slabs(22, P['stone_brick_cut'], P['stone_brick_mortar'], size=8)); put(53, crate()); put(54, tile_lattice())
    else:
        put(52, stone_brick()); put(53, crate()); put(54, ceramic())
    candy = P.get('candy_wool', {})
    for n, c in P['wools'].items():
        put(n, candy_wool(candy[n], 100 + n) if n in candy else wool(c, 100 + n))
    put(86, magma())
    if round8:
        put(SLOT_LIGHT, sprite('light')); put(SLOT_PANE, pane_face()); put(SLOT_PANE_EDGE, pane_edge())
        for n, img in (P['extra']() if 'extra' in P else {}).items(): put(n, img)     # Dango Blocks' furniture
    return atlas

def png_bytes(arr):
    import io
    b = io.BytesIO(); Image.fromarray(arr, 'RGBA').save(b, 'PNG'); return b.getvalue()


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from make_pack import THEMES
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    out = args[0] if args else '.'
    name = args[1] if len(args) > 1 else 'storybook'
    os.makedirs(out, exist_ok=True)
    Image.fromarray(build(THEMES[name]['blocks'], round8='--no-round8' not in sys.argv), 'RGBA').save(os.path.join(out, 'terrain.png'))
    print('wrote', os.path.join(out, 'terrain.png'), '(%s)' % name)
