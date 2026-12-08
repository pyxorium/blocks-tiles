"""Thunderbird Blocks: builds the Soria Moria world (a ClassicWorld .cw file) from code.

A dark hill where you start; layered ridges going north, fading into the haze; far, far away on the
last ridge, a small gold palace, the only warm bright thing. A nod to Theodor Kittelsen's
"Far, far away he saw something bright and glittering" (1900, public domain): mood only, in blocks.

Usage: python3 make_soria_moria.py OUT.cw [--label]
  --label  also write OUT.bin with the tile's 8-byte label ("TBLOCKS1") in front.
Block ids are ClassiCube's (classic + CPE). X runs east, Z south, Y up; you start in the south
looking north.
"""
import sys, os, gzip, struct
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else 'soria-moria.cw'
LABEL = b'TBLOCKS1'

W, H, L = 320, 96, 320                   # X, Y, Z
WATER = 20                                # sea / lake level (also the edge water)
rng = np.random.default_rng(1900)         # the painting's year

# ---- block ids ----
AIR, STONE, GRASS, DIRT, COBBLE, PLANKS = 0, 1, 2, 3, 4, 5
BEDROCK, WATER_B, SAND, GRAVEL, LOG, LEAVES = 7, 8, 12, 13, 17, 18
GLASS, RED_WOOL, DANDELION, ROSE, GOLD = 20, 21, 37, 38, 41
SLAB, BOOKSHELF, MOSSY, OBSIDIAN = 44, 47, 48, 49
SANDSTONE, FIRE, FOREST_WOOL, CERAMIC, PILLAR, CRATE, STONE_BRICK = 52, 54, 56, 61, 63, 64, 65

# ---- smooth noise helpers ----
def smooth_noise(cell, seed):
    r = np.random.default_rng(seed)
    gx, gz = W // cell + 2, L // cell + 2
    g = r.random((gz, gx))
    zs, xs = np.mgrid[0:L, 0:W]
    x, z = xs / cell, zs / cell
    x0, z0 = np.floor(x).astype(int), np.floor(z).astype(int)
    fx, fz = x - x0, z - z0
    fx, fz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    a = g[z0, x0] * (1 - fx) + g[z0, x0 + 1] * fx
    b = g[z0 + 1, x0] * (1 - fx) + g[z0 + 1, x0 + 1] * fx
    return a * (1 - fz) + b * fz      # 0..1

zs, xs = np.mgrid[0:L, 0:W].astype(np.float64)

# ---- the land: a valley floor, three ridges, the palace ridge, and the starting hill ----
height = np.full((L, W), 21.0)
height += (smooth_noise(48, 1) - 0.5) * 4            # broad, gentle rolls (few small steps)

SPAWN_X, SPAWN_Z = 160, 292
PALACE_X, PALACE_Z = 160, 126

def ridge(zc, top, width, wobble, seed, notch=0.0):
    """an east-west ridge, its line wandering north and south, its crest rising and falling;
    notch lowers it towards the middle, so the view from the hill reaches the palace"""
    line = zc + (smooth_noise(64, seed)[0, :] - 0.5) * wobble          # per x
    crest = top + (smooth_noise(48, seed + 1)[0, :] - 0.5) * 6
    xa = np.arange(W)
    crest = crest - notch * np.exp(-((xa - SPAWN_X) / 38.0) ** 2)
    d = zs - line[None, :]
    return np.maximum(0, crest[None, :] - 21) * np.exp(-(d / width) ** 2)

# near to far: each ridge a little higher, each with a saddle where you look through
height = np.maximum(height, 21 + ridge(248, 33, 11, 22, 10, notch=4))
height = np.maximum(height, 21 + ridge(208, 37, 12, 26, 20, notch=5))
height = np.maximum(height, 21 + ridge(168, 41, 13, 30, 30, notch=5))
# behind the palace: farther, higher ridges fading into the haze
height = np.maximum(height, 21 + ridge(84, 54, 16, 30, 40))
height = np.maximum(height, 21 + ridge(40, 62, 18, 26, 50))
# the palace sits on a broad, level shoulder
pd = np.hypot((xs - PALACE_X) / 26, (zs - PALACE_Z) / 20)
height = np.where(pd < 1, 52, np.maximum(height, 52 - np.maximum(0, pd - 1) * 14))
# the starting hill: dark, round-topped, looking north
hd = np.hypot(xs - SPAWN_X, (zs - SPAWN_Z) * 1.2)
height = np.maximum(height, 47 - (hd / 22) ** 2 * 16)
# lakes in the low valleys
lakes = smooth_noise(30, 5)
height = np.where((height < 23.5) & (lakes > 0.55), height - (lakes - 0.55) * 18, height)
# soft walls at the world's edge, so the land doesn't stop at a cliff into water
edge = np.minimum(np.minimum(xs, W - 1 - xs), np.minimum(zs, L - 1 - zs))
EDGE_LEVEL = 35                    # beyond the map: a hazy plain at this level, meeting the rim
height = np.where(edge < 10, np.maximum(height, 21 + (10 - edge) * 1.4), height)

# keep slopes walkable (at most about one block per block), then round to blocks
for _ in range(6):
    p = np.pad(height, 1, mode='edge')
    nb = np.maximum.reduce([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]])
    height = np.minimum(height, nb + 1.0) * 0.5 + height * 0.5
H_INT = np.clip(np.round(height).astype(int), 4, H - 12)

# ---- fill the blocks ----
blocks = np.zeros((H, L, W), dtype=np.uint8)      # [y, z, x]
yy = np.arange(H)[:, None, None]
top = H_INT[None, :, :]
blocks[(yy < top - 4)] = STONE
blocks[(yy >= top - 4) & (yy < top)] = DIRT
surface = np.where(H_INT <= WATER, SAND, GRASS)
blocks[yy[:, 0, 0] == 0] = BEDROCK
for y in range(H):
    layer = blocks[y]
    layer[H_INT - 1 == y] = surface[H_INT - 1 == y]
    if y < WATER:
        layer[(H_INT <= y) & (layer == AIR)] = WATER_B
# stone shows through on the steepest, highest ground
steep = (np.abs(np.gradient(height)[0]) + np.abs(np.gradient(height)[1])) > 1.3
for z, x in zip(*np.nonzero(steep & (H_INT > 44))):
    blocks[H_INT[z, x] - 1, z, x] = STONE

def set_b(x, y, z, b):
    if 0 <= x < W and 0 <= y < H and 0 <= z < L: blocks[y, z, x] = b
def get_b(x, y, z):
    return blocks[y, z, x] if (0 <= x < W and 0 <= y < H and 0 <= z < L) else AIR
def ground(x, z):
    return int(H_INT[z, x])          # first air block above the land

# ---- the path, from the hilltop down through the valleys and up to the palace gate ----
path = []
pz = SPAWN_Z - 4
px = float(SPAWN_X)
wander = smooth_noise(24, 7)[:, 0]
while pz > PALACE_Z + 16:
    target = SPAWN_X + (wander[pz] - 0.5) * 50 * min(1, (SPAWN_Z - pz) / 40) * min(1, (pz - PALACE_Z - 16) / 40)
    px += np.clip(target - px, -0.8, 0.8)
    path.append((int(round(px)), pz))
    pz -= 1
for x, z in path:
    for dx in (0, 1):
        xx = x + dx
        g = ground(xx, z)
        if g - 1 <= WATER:                      # a plank bridge over the lakes
            set_b(xx, WATER, z, PLANKS)
        else:
            set_b(xx, g - 1, z, GRAVEL)
            for y in range(g, g + 3): set_b(xx, y, z, AIR)
path_cells = {(x + dx, z) for x, z in path for dx in (-2, -1, 0, 1, 2, 3)}

# ---- trees: dark spruces, thicker on the near ridges and the starting hill ----
def spruce(x, z, size):
    g = ground(x, z)
    if g <= WATER + 1 or get_b(x, g - 1, z) != GRASS: return
    trunk = 4 + size
    for y in range(g, g + trunk): set_b(x, y, z, LOG)
    for i in range(size + 3):
        y = g + trunk - i
        r = min(3, (i + 1) // 2)
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if abs(dx) + abs(dz) <= r + (1 if i % 2 else 0) and get_b(x + dx, y, z + dz) == AIR:
                    set_b(x + dx, y, z + dz, LEAVES)
    set_b(x, g + trunk + 1, z, LEAVES)

density = smooth_noise(20, 9)
for _ in range(2600):
    x, z = int(rng.integers(12, W - 12)), int(rng.integers(12, L - 12))
    if (x, z) in path_cells: continue
    if np.hypot(x - PALACE_X, z - PALACE_Z) < 34: continue
    if np.hypot(x - SPAWN_X, z - SPAWN_Z) < 7: continue          # keep the hilltop clear for the view
    if abs(x - SPAWN_X) < 34 + (SPAWN_Z - z) * 0.12 and PALACE_Z < z < SPAWN_Z - 6: continue   # the view
    if z < PALACE_Z - 20 and rng.random() < 0.85: continue        # far ridges mostly bare
    if density[z, x] < 0.5: continue
    spruce(x, z, int(rng.integers(0, 4)))

# flowers in the meadows
for _ in range(500):
    x, z = int(rng.integers(5, W - 5)), int(rng.integers(5, L - 5))
    g = ground(x, z)
    if np.hypot(x - SPAWN_X, z - SPAWN_Z) < 10: continue          # keep the hilltop clear
    if get_b(x, g - 1, z) == GRASS and get_b(x, g, z) == AIR and (x, z) not in path_cells:
        set_b(x, g, z, DANDELION if rng.random() < 0.6 else ROSE)

# ---- the palace: gold walls, four corner towers, a tall middle tower, a gate facing you ----
base = 52                        # the shoulder's level
X0, X1 = PALACE_X - 10, PALACE_X + 10          # 21 wide
Z0, Z1 = PALACE_Z - 7, PALACE_Z + 7            # 15 deep
WALL_H = 8

def box(x0, x1, y0, y1, z0, z1, b):
    blocks[y0:y1 + 1, z0:z1 + 1, x0:x1 + 1] = b

# a level courtyard of stone brick around it, and clear air above
box(X0 - 6, X1 + 6, base - 3, base - 1, Z0 - 6, Z1 + 8, STONE_BRICK)
box(X0 - 6, X1 + 6, base, H - 1, Z0 - 6, Z1 + 8, AIR)
# the hall
box(X0, X1, base, base + WALL_H, Z0, Z1, GOLD)
box(X0 + 1, X1 - 1, base, base + WALL_H - 1, Z0 + 1, Z1 - 1, AIR)
box(X0 + 1, X1 - 1, base - 1, base - 1, Z0 + 1, Z1 - 1, CERAMIC)          # tiled floor
# stepped gold roof
for i in range(5):
    box(X0 + i, X1 - i, base + WALL_H + i, base + WALL_H + i, Z0 + i, Z1 - i, GOLD)
    if i < 4: box(X0 + i + 1, X1 - i - 1, base + WALL_H + i, base + WALL_H + i, Z0 + i + 1, Z1 - i - 1, AIR)
# windows along the long walls
for x in range(X0 + 3, X1 - 2, 4):
    for y in (base + 3, base + 4, base + 5):
        set_b(x, y, Z0, GLASS); set_b(x, y, Z1, GLASS)
for z in range(Z0 + 4, Z1 - 3, 4):
    for y in (base + 3, base + 4, base + 5):
        set_b(X0, y, z, GLASS); set_b(X1, y, z, GLASS)
# the gate, facing south (toward where you start): 3 wide, 5 high, a pillar each side
for x in range(PALACE_X - 1, PALACE_X + 2):
    for y in range(base, base + 5): set_b(x, y, Z1, AIR)
for y in range(base, base + 7):
    set_b(PALACE_X - 2, y, Z1 + 1, PILLAR); set_b(PALACE_X + 2, y, Z1 + 1, PILLAR)
box(PALACE_X - 2, PALACE_X + 2, base + 7, base + 7, Z1 + 1, Z1 + 1, GOLD)
# steps up from the path to the courtyard
for i in range(4):
    box(PALACE_X - 1, PALACE_X + 2, base - 3 - i, base - 1 - i, Z1 + 9 + i, Z1 + 9 + i, STONE_BRICK)

def tower(cx, cz, r, h, spire):
    box(cx - r, cx + r, base, base + h, cz - r, cz + r, GOLD)
    box(cx - r + 1, cx + r - 1, base, base + h - 1, cz - r + 1, cz + r - 1, AIR)
    for y in (base + h - 4, base + h - 3):
        set_b(cx, y, cz - r, GLASS); set_b(cx, y, cz + r, GLASS)
        set_b(cx - r, y, cz, GLASS); set_b(cx + r, y, cz, GLASS)
    for i in range(r + 1):                     # pointed roof
        box(cx - r + i, cx + r - i, base + h + 1 + i, base + h + 1 + i, cz - r + i, cz + r - i, GOLD)
    for y in range(base + h + r + 2, base + h + r + 2 + spire): set_b(cx, y, cz, GOLD)

for cx in (X0, X1):
    for cz in (Z0, Z1):
        tower(cx, cz, 2, WALL_H + 5, 2)
tower(PALACE_X, PALACE_Z - 1, 3, WALL_H + 11, 4)        # the tall middle tower, seen from afar
# open the middle tower into the hall
box(PALACE_X - 2, PALACE_X + 2, base, base + 5, PALACE_Z + 2, PALACE_Z + 2, AIR)

# ---- inside: something to find ----
# a red carpet from the gate to a hearth
box(PALACE_X - 1, PALACE_X + 1, base - 1, base - 1, Z0 + 3, Z1 - 1, RED_WOOL)
set_b(PALACE_X, base - 1, Z0 + 2, OBSIDIAN); set_b(PALACE_X, base, Z0 + 2, FIRE)
for dx in (-1, 1):
    for y in range(base, base + 3): set_b(PALACE_X + dx, y, Z0 + 2, COBBLE)
set_b(PALACE_X, base + 2, Z0 + 2, COBBLE)
# bookshelves along the side walls, pillars down the hall
for z in range(Z0 + 2, Z1 - 1):
    if z % 4 == 0: continue
    for y in (base, base + 1): set_b(X0 + 1, y, z, BOOKSHELF); set_b(X1 - 1, y, z, BOOKSHELF)
for x in (PALACE_X - 5, PALACE_X + 5):
    for z in (Z0 + 4, Z1 - 4):
        for y in range(base, base + WALL_H): set_b(x, y, z, PILLAR)
# a small indoor garden of roses and dandelions, and a crate left for whoever gets here
for x in range(PALACE_X - 8, PALACE_X - 5):
    for z in range(Z1 - 4, Z1 - 1):
        set_b(x, base - 1, z, GRASS); set_b(x, base, z, ROSE if (x + z) % 2 else DANDELION)
for x in range(PALACE_X + 6, PALACE_X + 9):
    for z in range(Z1 - 4, Z1 - 1):
        set_b(x, base - 1, z, GRASS); set_b(x, base, z, DANDELION if (x + z) % 2 else ROSE)
set_b(PALACE_X + 3, base, Z0 + 2, CRATE); set_b(PALACE_X + 4, base, Z0 + 2, CRATE); set_b(PALACE_X + 3, base + 1, Z0 + 2, CRATE)
# lanterns of glass and fire? fire burns on obsidian only at the hearth; keep the rest still

# ---- the starting hill: a dark, mossy outcrop of rock to stand on ----
sg = ground(SPAWN_X, SPAWN_Z)
rock = smooth_noise(4, 11)
for z in range(SPAWN_Z - 9, SPAWN_Z + 10):
    for x in range(SPAWN_X - 9, SPAWN_X + 10):
        d = np.hypot(x - SPAWN_X, (z - SPAWN_Z) * 1.2)
        if d < 7.5 + rock[z, x] * 2.5 and (x, z) not in path_cells:
            g = ground(x, z)
            set_b(x, g - 1, z, MOSSY if rock[z, x] > 0.45 else COBBLE)
            if get_b(x, g, z) in (ROSE, DANDELION): set_b(x, g, z, AIR)
for dx, dz in [(-4, 3), (5, 2), (-6, 5), (3, 5)]:     # behind and beside you, not in the view
    g = ground(SPAWN_X + dx, SPAWN_Z + dz)
    set_b(SPAWN_X + dx, g, SPAWN_Z + dz, MOSSY)

# ---- write the ClassicWorld file ----
def nbt_name(n): b = n.encode(); return struct.pack('>H', len(b)) + b
def t_byte(n, v): return b'\x01' + nbt_name(n) + struct.pack('>B', v)
def t_short(n, v): return b'\x02' + nbt_name(n) + struct.pack('>h', v)
def t_int(n, v): return b'\x03' + nbt_name(n) + struct.pack('>i', v)
def t_float(n, v): return b'\x05' + nbt_name(n) + struct.pack('>f', v)
def t_bytes(n, data): return b'\x07' + nbt_name(n) + struct.pack('>i', len(data)) + data
def t_str(n, s): b = s.encode(); return b'\x08' + nbt_name(n) + struct.pack('>H', len(b)) + b
def t_comp(n, *kids): return b'\x0a' + nbt_name(n) + b''.join(kids) + b'\x00'
def colour(n, hexs):
    h = hexs.lstrip('#'); r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return t_comp(n, t_short('R', r), t_short('G', g), t_short('B', b))

ENV = {
    'Sky':      '#4f6b9c',   # dusky blue overhead
    'Fog':      '#ead9ae',   # a warm, glowing horizon; far ridges fade into it
    'Cloud':    '#4f6b9c',   # (clouds kept out of sight: the painting's sky is clear)
    'Sunlight': '#e4e8f2',   # cool light: the land reads blue-green, the gold still glows
    'Ambient':  '#4a5470',   # cool, dark shadows (the near hill reads dark)
}
yaw = 0          # facing north (-Z), straight at the palace; checked in the game
pitch = 0
for arg in sys.argv:                 # --yaw=N (packed, 256 = a full turn) for the card picture only
    if arg.startswith('--yaw='): yaw = int(arg[6:]) % 256
    if arg.startswith('--pitch='): pitch = int(arg[8:]) % 256
uuid = bytes(rng.integers(0, 256, 16, dtype=np.uint8))
nbt = t_comp('ClassicWorld',
    t_byte('FormatVersion', 1),
    t_str('Name', 'Soria Moria'),
    t_bytes('UUID', uuid),
    t_short('X', W), t_short('Y', H), t_short('Z', L),
    t_comp('Spawn', t_short('X', SPAWN_X), t_short('Y', sg + 1), t_short('Z', SPAWN_Z),
           t_byte('H', yaw), t_byte('P', pitch)),
    t_bytes('BlockArray', blocks.tobytes()),       # [y][z][x], as ClassiCube stores it
    t_comp('Metadata', t_comp('CPE',
        t_comp('EnvWeatherType', t_byte('WeatherType', 0)),
        t_comp('EnvColors', *[colour(k, v) for k, v in ENV.items()]),
        t_comp('EnvMapAspect',
               t_short('EdgeBlock', GRASS), t_short('SideBlock', DIRT),
               t_int('EdgeHeight', EDGE_LEVEL), t_int('CloudsHeight', 140),
               t_float('CloudsSpeed', 0.4), t_byte('ExpFog', 0)),
    )),
)
data = gzip.compress(nbt, 9, mtime=0)
open(OUT, 'wb').write(data)
print('wrote', OUT, len(data), 'bytes; spawn', SPAWN_X, sg + 1, SPAWN_Z, '; palace base', base)
if '--label' in sys.argv:
    open(OUT + '.bin', 'wb').write(LABEL + data)
    print('wrote', OUT + '.bin')
