"""A small test world: flat grass with a ring of stone walls 3 blocks from the spawn, so whichever way the
player faces at the start, the crosshair rests on a wall (a right click then places a block on it)."""
import sys, struct, gzip
import numpy as np
Wd, Hd, Ld = 64, 32, 64
b = np.zeros((Hd, Ld, Wd), np.uint8); b[0] = 7; b[1:12] = 3; b[12] = 2
for x in range(29, 36):
    for z in range(29, 36):
        if max(abs(x - 32), abs(z - 32)) == 3: b[13:21, z, x] = 1
def nm(n): e = n.encode(); return struct.pack('>H', len(e)) + e
nbt = (b'\x0a' + nm('ClassicWorld') + b'\x01' + nm('FormatVersion') + b'\x01'
       + b'\x07' + nm('UUID') + struct.pack('>i', 16) + bytes(16)
       + b'\x02' + nm('X') + struct.pack('>h', Wd) + b'\x02' + nm('Y') + struct.pack('>h', Hd) + b'\x02' + nm('Z') + struct.pack('>h', Ld)
       + b'\x0a' + nm('Spawn') + b'\x02' + nm('X') + struct.pack('>h', 32) + b'\x02' + nm('Y') + struct.pack('>h', 14)
       + b'\x02' + nm('Z') + struct.pack('>h', 32) + b'\x01' + nm('H') + b'\x07' + b'\x01' + nm('P') + b'\x00' + b'\x00'
       + b'\x07' + nm('BlockArray') + struct.pack('>i', b.size) + b.tobytes() + b'\x00')
open(sys.argv[1], 'wb').write(gzip.compress(nbt, mtime=0))
