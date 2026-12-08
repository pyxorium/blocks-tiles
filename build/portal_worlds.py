"""Thunderbird Blocks, round 9: the shared portal test worlds, and what a reader must find in them.

Usage: python3 portal_worlds.py OUT_DIR
Writes OUT_DIR/<name>.cw for each test world and OUT_DIR/expected.json: for every world, the gateways a reader must
find (in order) and, for each gateway, where a traveller arriving through it must stand. The tile (check_round9.py)
and Raku (its .cw reader and check_world_portals.py) are both checked against the same file, so they group panes
the same way (G2).

The rules this file holds (round 9, G2 and G3):
  Which blocks are portal panes:
    id 67 is the north-south pane and id 68 the west-east pane, when the world defines that id with the name
    "Portal pane-NS" / "Portal pane-WE", or when the world defines neither 67 nor 68 (the tile then adds the
    panes as the world opens, round 8, B2). An id the world defines as anything else is not a pane.
    ("-NS" is thin across x and spans north-south, so its passage runs west-east; "-WE" is thin across z.)
  Which panes make one gateway:
    panes of the same kind that touch by a face (up, down, or any side). Two kinds never join; panes that touch only
    at an edge or a corner don't join.
  A gateway: its box (the smallest and largest block coordinates it covers, both included) and its axis
    ('ns' or 'we', the kind of its panes).
  Their order: by the box's smallest x, then z, then y, then axis ('ns' before 'we'). Raku numbers gateways in this
    order when a world has no `gateways` field yet (gate-1 is the first).
  Where a traveller arrives (G3): one block out from the gateway on one of its two open sides (for 'we' the blocks
    at z = min.z - 1 and z = max.z + 1, for 'ns' at x = min.x - 1 and x = max.x + 1), feet at the box's lowest y,
    across the middle of the gateway, facing away from it. A side has room when, in every block column the player's
    body (0.6 wide) covers at that spot, the block under the feet is solid and the two above it are not. If both
    sides have room, the one nearer the world's spawn (if equal, the first: smaller z / smaller x). No room on
    either side: the world's start point.
  Facing away, as a yaw in degrees: 0 north (-z), 90 east (+x), 180 south (+z), 270 west (-x).
"""
import sys, os, json, gzip, struct
import numpy as np

W, H, L = 64, 32, 64
GROUND = 12                    # the grass layer; players stand at y = 13
AIR, STONE, GRASS, DIRT, BEDROCK, GOLD, GLASS, LEAVES = 0, 1, 2, 3, 7, 41, 20, 18
NS, WE = 67, 68
SOLID = {STONE, GRASS, DIRT, BEDROCK, GOLD, GLASS, LEAVES}   # the blocks these worlds use that a player stands on

def nm(n): e = n.encode(); return struct.pack('>H', len(e)) + e
def u8(name, v): return b'\x01' + nm(name) + bytes([v])
def u16(name, v): return b'\x02' + nm(name) + struct.pack('>h', v)
def arr(name, data): return b'\x07' + nm(name) + struct.pack('>i', len(data)) + bytes(data)

def blockdef(bid, name, coords, tex, collide=0, bright=0xC6, draw=3, sound=6):
    body = (u8('ID', bid) + u16('ID2', bid) + u8('CollideType', collide) + b'\x05' + nm('Speed') + struct.pack('>f', 1.0)
            + arr('Textures', list(tex) + [0] * 6) + u8('TransmitsLight', 1) + u8('WalkSound', sound)
            + u8('FullBright', bright) + u8('Shape', coords[4]) + u8('BlockDraw', draw)
            + arr('Fog', [0xFF, 0, 0, 0]) + arr('Coords', coords) + b'\x08' + nm('Name') + nm(name))
    return b'\x0a' + nm('Block%04X' % bid) + body + b'\x00'

PANE_DEFS = (blockdef(NS, 'Portal pane-NS', [7, 0, 0, 9, 16, 16], [98, 98, 97, 97, 98, 98])
             + blockdef(WE, 'Portal pane-WE', [0, 0, 7, 16, 16, 9], [98, 98, 98, 98, 97, 97]))
RUBY_67 = blockdef(NS, 'Ruby', [0, 0, 0, 16, 16, 16], [64] * 6, collide=2, bright=0, draw=0, sound=4)

def write_cw(path, blocks, spawn, defs):
    """blocks: a numpy array [y][z][x]; spawn: (x, y, z, heading 0-255); defs: BlockDefinitions entries or b''."""
    meta = (b'\x0a' + nm('Metadata') + b'\x0a' + nm('CPE') + b'\x0a' + nm('BlockDefinitions') + defs + b'\x00'
            + b'\x00' + b'\x00') if defs else b''
    sx, sy, sz, sh = spawn
    nbt = (b'\x0a' + nm('ClassicWorld') + u8('FormatVersion', 1) + arr('UUID', bytes(16))
           + u16('X', W) + u16('Y', H) + u16('Z', L)
           + b'\x0a' + nm('Spawn') + u16('X', sx) + u16('Y', sy) + u16('Z', sz) + u8('H', sh) + u8('P', 0) + b'\x00'
           + b'\x07' + nm('BlockArray') + struct.pack('>i', blocks.size) + blocks.astype(np.uint8).tobytes()
           + meta + b'\x00')
    with open(path, 'wb') as f: f.write(gzip.compress(nbt, mtime=0))

def flat():
    b = np.zeros((H, L, W), np.uint8)
    b[0] = BEDROCK; b[1:GROUND] = DIRT; b[GROUND] = GRASS
    return b
def put(b, x, y, z, v): b[y, z, x] = v
def fill(b, x0, y0, z0, x1, y1, z1, v): b[y0:y1 + 1, z0:z1 + 1, x0:x1 + 1] = v

def gate_we(b, x0, x1, z, y0=13, height=2, frame=True):
    """a west-east doorway (panes 68) at row z, x0..x1, y0 up, framed in gold."""
    fill(b, x0, y0, z, x1, y0 + height - 1, z, WE)
    if frame:
        fill(b, x0 - 1, y0 - 1, z, x0 - 1, y0 + height, z, GOLD); fill(b, x1 + 1, y0 - 1, z, x1 + 1, y0 + height, z, GOLD)
        fill(b, x0, y0 + height, z, x1, y0 + height, z, GOLD); fill(b, x0, y0 - 1, z, x1, y0 - 1, z, GOLD)
def gate_ns(b, z0, z1, x, y0=13, height=2, frame=True):
    fill(b, x, y0, z0, x, y0 + height - 1, z1, NS)
    if frame:
        fill(b, x, y0 - 1, z0 - 1, x, y0 + height, z0 - 1, GOLD); fill(b, x, y0 - 1, z1 + 1, x, y0 + height, z1 + 1, GOLD)
        fill(b, x, y0 + height, z0, x, y0 + height, z1, GOLD); fill(b, x, y0 - 1, z0, x, y0 - 1, z1, GOLD)

# ---------- the test worlds ----------
def worlds():
    out = {}
    # 1. one doorway, open both ways; the spawn to the south, so a traveller arrives on the south side
    b = flat(); gate_we(b, 20, 20, 30); out['one-door'] = (b, (20, 13, 50, 0), PANE_DEFS)
    # 2. two gateways, one of each kind, far apart; the spawn to the north-west
    b = flat(); gate_we(b, 20, 20, 30); gate_ns(b, 20, 21, 40, height=3); out['two-gates'] = (b, (5, 13, 5, 0), PANE_DEFS)
    # 3. a wide arch, 4 across and 3 high
    b = flat(); gate_we(b, 10, 13, 30, height=3); out['wide-arch'] = (b, (32, 13, 10, 128), PANE_DEFS)
    # 4. kinds and edges: a WE pair touching an NS pane (two gateways); two WE panes touching only at an edge (two more)
    b = flat()
    put(b, 10, 13, 30, WE); put(b, 11, 13, 30, WE); put(b, 12, 13, 30, NS)
    put(b, 30, 13, 30, WE); put(b, 31, 14, 30, WE)
    out['kinds-and-edges'] = (b, (32, 13, 50, 0), PANE_DEFS)
    # 5. a thick doorway: two layers of WE panes, face to face (one gateway, two deep)
    b = flat(); fill(b, 20, 13, 30, 20, 14, 31, WE); out['thick'] = (b, (20, 13, 50, 0), PANE_DEFS)
    # 6. walled in: stone right in front of and behind the doorway (arrival: the start point)
    b = flat(); gate_we(b, 20, 20, 30); fill(b, 19, 13, 29, 21, 15, 29, STONE); fill(b, 19, 13, 31, 21, 15, 31, STONE)
    out['walled'] = (b, (20, 13, 50, 0), PANE_DEFS)
    # 7. open on one side only: a wall on the south side, though the spawn is to the south (arrival: north side)
    b = flat(); gate_we(b, 20, 20, 30); fill(b, 19, 13, 31, 21, 15, 31, STONE); out['one-side'] = (b, (20, 13, 50, 0), PANE_DEFS)
    # 8. floating: a doorway in the air, nothing to stand on either side (arrival: the start point)
    b = flat(); gate_ns(b, 30, 30, 30, y0=20); out['floating'] = (b, (10, 13, 10, 0), PANE_DEFS)
    # 9. low ceiling on the near side: only one air block above the ground to the south (no room); north side open
    b = flat(); gate_we(b, 20, 20, 30); fill(b, 19, 14, 31, 21, 14, 31, STONE); out['low-ceiling'] = (b, (20, 13, 50, 0), PANE_DEFS)
    # 10. at the world's edge: an NS doorway at x = 0 (the west side is outside the world: arrival east)
    b = flat(); gate_ns(b, 30, 30, 0, frame=False); out['edge'] = (b, (40, 13, 30, 0), PANE_DEFS)
    # 11. no block definitions at all (a world from before round 8 with ids 67/68 placed by hand): still panes
    b = flat(); gate_we(b, 20, 20, 30); out['no-defs'] = (b, (20, 13, 50, 0), b'')
    # 12. a world that uses 67 for a block of its own: neither 67 nor 68 are panes there
    b = flat(); put(b, 20, 13, 30, NS); put(b, 22, 13, 30, WE); out['own-67'] = (b, (20, 13, 50, 0), RUBY_67)
    # 13. an L of NS panes (one gateway whose box is not all panes) and an empty world (none)
    b = flat(); put(b, 30, 13, 20, NS); put(b, 30, 14, 20, NS); put(b, 30, 13, 21, NS); out['l-shape'] = (b, (10, 13, 10, 0), PANE_DEFS)
    out['none'] = (flat(), (32, 13, 32, 0), PANE_DEFS)
    return out

# ---------- the reference reader (the rules above, in plain Python) ----------
def pane_ids(defs):
    names = {}
    i = 0
    while i < len(defs):   # read back the names this file wrote (ID2 and Name of each entry)
        j = defs.find(b'\x02\x00\x03ID2', i)
        if j < 0: break
        bid = struct.unpack('>h', defs[j + 6:j + 8])[0]
        k = defs.find(b'\x08\x00\x04Name', j); n = struct.unpack('>H', defs[k + 7:k + 9])[0]
        names[bid] = defs[k + 9:k + 9 + n].decode(); i = k + 9 + n
    if NS not in names and WE not in names: return {NS: 'ns', WE: 'we'}
    out = {}
    if names.get(NS) == 'Portal pane-NS': out[NS] = 'ns'
    if names.get(WE) == 'Portal pane-WE': out[WE] = 'we'
    return out

def find_gateways(b, panes):
    seen = np.zeros(b.shape, bool); found = []
    for (y, z, x) in zip(*np.nonzero(np.isin(b, list(panes)))):
        if seen[y, z, x]: continue
        kind = b[y, z, x]; stack = [(y, z, x)]; seen[y, z, x] = True
        lo = [x, y, z]; hi = [x, y, z]
        while stack:
            cy, cz, cx = stack.pop()
            lo = [min(lo[0], cx), min(lo[1], cy), min(lo[2], cz)]; hi = [max(hi[0], cx), max(hi[1], cy), max(hi[2], cz)]
            for dy, dz, dx in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                ny, nz, nx = cy + dy, cz + dz, cx + dx
                if 0 <= ny < H and 0 <= nz < L and 0 <= nx < W and not seen[ny, nz, nx] and b[ny, nz, nx] == kind:
                    seen[ny, nz, nx] = True; stack.append((ny, nz, nx))
        found.append({'box': {'min': [int(v) for v in lo], 'max': [int(v) for v in hi]}, 'axis': panes[kind]})
    found.sort(key=lambda g: (g['box']['min'][0], g['box']['min'][2], g['box']['min'][1], g['axis']))
    return found

def solid(b, x, y, z):
    if not (0 <= x < W and 0 <= z < L): return None   # outside the world: no room
    if y < 0: return True
    if y >= H: return False
    return int(b[y, z, x]) in SOLID

def arrival(b, g, spawn):
    lo, hi = g['box']['min'], g['box']['max']; y = lo[1]
    sides = []
    if g['axis'] == 'we':
        cx = (lo[0] + hi[0] + 1) / 2
        for z, yaw in ((lo[2] - 1, 0), (hi[2] + 1, 180)): sides.append(((cx, y, z + 0.5), yaw, [(c, z) for c in cols(cx)]))
    else:
        cz = (lo[2] + hi[2] + 1) / 2
        for x, yaw in ((lo[0] - 1, 270), (hi[0] + 1, 90)): sides.append(((x + 0.5, y, cz), yaw, [(x, c) for c in cols(cz)]))
    good = []
    for pos, yaw, columns in sides:
        if all(solid(b, cx_, y - 1, cz_) is True and solid(b, cx_, y, cz_) is False and solid(b, cx_, y + 1, cz_) is False
               for cx_, cz_ in columns):
            good.append((pos, yaw))
    if not good: return 'start'
    sx, sz = spawn[0] + 0.5, spawn[2] + 0.5
    good.sort(key=lambda p: (p[0][0] - sx) ** 2 + (p[0][2] - sz) ** 2)   # stable: equal distances keep the first side
    pos, yaw = good[0]
    return {'pos': [pos[0], pos[1], pos[2]], 'yaw': yaw}

def cols(c):
    import math
    return sorted({math.floor(c - 0.3), math.floor(c + 0.3)})

def main(out):
    os.makedirs(out, exist_ok=True)
    expected = {}
    for name, (b, spawn, defs) in worlds().items():
        write_cw(os.path.join(out, name + '.cw'), b, spawn, defs)
        gws = find_gateways(b, pane_ids(defs))
        for g in gws: g['arrive'] = arrival(b, g, spawn)
        expected[name] = {'spawn': list(spawn[:3]), 'gateways': gws}
    with open(os.path.join(out, 'expected.json'), 'w') as f: json.dump(expected, f, indent=1)
    return expected

if __name__ == '__main__':
    e = main(sys.argv[1])
    for k, v in e.items(): print(k, [(g['axis'], g['box']['min'], g['box']['max'], g['arrive']) for g in v['gateways']])
