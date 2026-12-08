"""Round 8 look round: Soria Moria copies with the torch/lantern and the portal pane as block definitions,
a test scene, and the spawn moved for matching views. For the comparison sheets only (not the game's B2 code).
Usage: python3 r8_world.py IN.cw OUT.cw SCENE        SCENE: start | gates | room | gates-close
"""
import sys, gzip, struct
import numpy as np

# ---------- a small NBT reader / writer (enough for .cw) ----------
def rd(b, i, t):
    if t == 1: return b[i], i + 1
    if t == 2: return struct.unpack('>h', b[i:i+2])[0], i + 2
    if t == 3: return struct.unpack('>i', b[i:i+4])[0], i + 4
    if t == 4: return struct.unpack('>q', b[i:i+8])[0], i + 8
    if t == 5: return struct.unpack('>f', b[i:i+4])[0], i + 4
    if t == 6: return struct.unpack('>d', b[i:i+8])[0], i + 8
    if t == 7:
        n = struct.unpack('>i', b[i:i+4])[0]; return bytearray(b[i+4:i+4+n]), i + 4 + n
    if t == 8:
        n = struct.unpack('>H', b[i:i+2])[0]; return b[i+2:i+2+n].decode(), i + 2 + n
    if t == 10:
        d = []
        while True:
            tt = b[i]; i += 1
            if tt == 0: return d, i
            n = struct.unpack('>H', b[i:i+2])[0]; name = b[i+2:i+2+n].decode(); i += 2 + n
            v, i = rd(b, i, tt); d.append([tt, name, v])
    raise ValueError('tag %d' % t)

def wr(t, v):
    if t == 1: return struct.pack('>B', v)
    if t == 2: return struct.pack('>h', v)
    if t == 3: return struct.pack('>i', v)
    if t == 5: return struct.pack('>f', v)
    if t == 7: return struct.pack('>i', len(v)) + bytes(v)
    if t == 8: e = v.encode(); return struct.pack('>H', len(e)) + e
    if t == 10: return b''.join(bytes([tt]) + wr(8, n) + wr(tt, vv) for tt, n, vv in v) + b'\x00'
    raise ValueError(t)

def get(d, name):
    for e in d:
        if e[1] == name: return e
    return None

# ---------- the new blocks (ids from 66, as B2 plans) ----------
LIGHT, PANE_NS, PANE_WE, HALF_NS, HALF_WE, FULL = 66, 67, 68, 69, 70, 71
SLOT_LIGHT, SLOT_PANE, SLOT_EDGE = 96, 97, 98

def blockdef(bid, name, tex6, draw, shape, coords, bright, sound):
    tex = bytes(tex6) + bytes(6)            # low bytes, then the high bytes (all 0 below 256)
    return [10, 'Block%02X%02X' % (bid >> 8, bid & 255), [
        [1, 'ID', bid], [2, 'ID2', bid], [1, 'CollideType', 0], [5, 'Speed', 1.0],
        [7, 'Textures', bytearray(tex)], [1, 'TransmitsLight', 1], [1, 'WalkSound', sound],
        [1, 'FullBright', bright], [1, 'Shape', shape], [1, 'BlockDraw', draw],
        [7, 'Fog', bytearray([0xFF, 0, 0, 0])], [7, 'Coords', bytearray(coords)], [8, 'Name', name]]]

def defs():
    E, F = SLOT_EDGE, SLOT_PANE
    WARM15 = 0x80 | 14            # modern brightness, "lava" light (warm, #FFEBC6 by default), level 14
    LAMP6 = 0x80 | 0x40 | 6       # modern brightness, "lamp" light (white), level 6: a soft glow
    TRANS = 3                     # DRAW_TRANSLUCENT
    return [
        blockdef(LIGHT, 'Torch', [SLOT_LIGHT] * 6, 0, 0, [0, 0, 0, 16, 16, 16], WARM15, 1),   # Shape 0 = sprite
        blockdef(PANE_NS, 'Portal pane-NS', [E, E, F, F, E, E], TRANS, 16, [7, 0, 0, 9, 16, 16], LAMP6, 6),
        blockdef(PANE_WE, 'Portal pane-WE', [E, E, E, E, F, F], TRANS, 16, [0, 0, 7, 16, 16, 9], LAMP6, 6),
        blockdef(HALF_NS, 'Portal pane half-NS', [E, E, F, F, E, E], TRANS, 16, [4, 0, 0, 12, 16, 16], LAMP6, 6),
        blockdef(HALF_WE, 'Portal pane half-WE', [E, E, E, E, F, F], TRANS, 16, [0, 0, 4, 16, 16, 12], LAMP6, 6),
        blockdef(FULL, 'Portal block', [F] * 6, TRANS, 16, [0, 0, 0, 16, 16, 16], LAMP6, 6),
    ]

# ---------- scenes ----------
GOLD, STONEBRICK, AIR, DIRT, GRASS, GLASS, PLANKS, SNOW_LAYER = 41, 65, 0, 3, 2, 20, 5, 53

def main():
    src, out, scene = sys.argv[1], sys.argv[2], sys.argv[3]
    root = rd(gzip.decompress(open(src, 'rb').read()), 1 + 2 + len('ClassicWorld'), 10)[0]
    W, H, L = get(root, 'X')[2], get(root, 'Y')[2], get(root, 'Z')[2]
    blocks = np.frombuffer(bytes(get(root, 'BlockArray')[2]), np.uint8).reshape(H, L, W).copy()
    def ground(x, z):
        col = blocks[:, z, x]; nz = np.nonzero(col)[0]; return int(nz.max()) if len(nz) else 0
    def setb(x, y, z, b): blocks[y, z, x] = b

    cpe = get(get(root, 'Metadata')[2], 'CPE')[2]
    cpe.append([10, 'BlockDefinitions', defs()])
    spawn = get(root, 'Spawn')[2]
    sx, sy, sz = 160, 48, 292
    yaw, pitch = 0, 0

    if scene in ('gates', 'gates-close', 'gates-side') or scene.startswith('gate-'):
        y0 = 47                                       # the outcrop's top at the start point
        for x in range(146, 175):                     # a level platform north of the start
            for z in range(274, 293):
                for y in range(1, y0):
                    if blocks[y, z, x] == AIR: setb(x, y, z, DIRT)
                setb(x, y0, z, GRASS)
                for y in range(y0 + 1, H): setb(x, y, z, AIR)
        z = 280
        for (x0, pane) in ((149, PANE_WE), (158, HALF_WE), (167, FULL)):   # thin, half, full: left to right
            for y in range(y0 + 1, y0 + 6):
                setb(x0, y, z, GOLD); setb(x0 + 3, y, z, GOLD)
            for x in range(x0, x0 + 4): setb(x, y0 + 5, z, GOLD)
            for x in (x0 + 1, x0 + 2):
                for y in range(y0 + 1, y0 + 5): setb(x, y, z, pane)
            setb(x0 - 1, y0 + 1, z + 1, LIGHT); setb(x0 + 4, y0 + 1, z + 1, LIGHT)
        if scene == 'gates':
            sx, sy, sz, pitch = 160, y0 + 1, 291, 250      # a little down (256 = a full turn)
        elif scene.startswith('gate-'):                   # gate-thin / gate-half / gate-full: a close-up
            gx = {'thin': 149, 'half': 158, 'full': 167}[scene[5:]]
            sx, sy, sz, pitch = gx + 5, y0 + 1, 285, 250
            yaw = 226
        elif scene == 'gates-side':
            sx, sy, sz, pitch = 173, y0 + 2, 285, 248      # nearly edge-on from the east: thickness shows
            yaw = 204
        else:
            sx, sy, sz, pitch = 174, y0 + 1, 288, 252      # from the south-east: the panes' edges show
            yaw = 216
    elif scene == 'room':
        # a closed stone-brick room east of the start, a light in one corner and a thin pane on the far wall
        x0, x1, z0, z1, y0 = 176, 186, 278, 288, 47
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                g = ground(x, z)
                for y in range(min(g, y0 - 1), y0): setb(x, y, z, DIRT)
                for y in range(y0, H): setb(x, y, z, AIR)
                setb(x, y0, z, PLANKS)
                setb(x, y0 + 6, z, STONEBRICK)
                if x in (x0, x1) or z in (z0, z1):
                    for y in range(y0 + 1, y0 + 6): setb(x, y, z, STONEBRICK)
        # gateway on the north wall (inside face), gold frame, thin panes
        zf = z0 + 1
        for y in range(y0 + 1, y0 + 6): setb(179, y, zf, GOLD); setb(182, y, zf, GOLD)
        for x in range(179, 183): setb(x, y0 + 5, zf, GOLD)
        for x in (180, 181):
            for y in range(y0 + 1, y0 + 5): setb(x, y, zf, PANE_WE)
        setb(178, y0 + 1, 283, LIGHT)                # the light on the floor, near the left wall
        sx, sy, sz, pitch = 184, y0 + 1, z1 - 1, 0
        yaw = 236
    spawn_set = {'X': sx, 'Y': sy, 'Z': sz, 'H': yaw, 'P': pitch}
    for e in spawn:
        if e[1] in spawn_set: e[2] = spawn_set[e[1]]
    get(root, 'BlockArray')[2] = bytearray(blocks.tobytes())
    data = b'\x0a' + wr(8, 'ClassicWorld') + wr(10, root)
    open(out, 'wb').write(gzip.compress(data, 9, mtime=0))
    print('wrote', out, scene)

if __name__ == '__main__':
    main()
