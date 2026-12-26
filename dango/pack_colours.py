"""Dango Blocks: each block's average colour from above, for topview.mjs.
Usage: python3 pack_colours.py PACK_DIR OUT.json   (PACK_DIR: make_pack.py's output, with terrain.png)"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
CLASSIC = {1: 1, 2: 0, 3: 2, 4: 16, 5: 4, 7: 17, 9: 14, 12: 18, 13: 19, 17: 21, 18: 22, 20: 49, 37: 13, 38: 12, 44: 6, 45: 7, 47: 4, 48: 36, 64: 53, 65: 52, 66: 96}
own = json.loads(subprocess.check_output(['node', '--input-type=module', '-e',
    f"import {{HOUSE_BLOCKS as h}} from 'file://{HERE}/dango.js'; console.log(JSON.stringify(h.map(d => [d.id, d.faces[0]])))"]))
at = np.array(Image.open(os.path.join(sys.argv[1], 'terrain.png')).convert('RGBA')).astype(float)
out = {}
for b, n in {**CLASSIC, **dict(own)}.items():
    c = at[n // 16 * 16:n // 16 * 16 + 16, n % 16 * 16:n % 16 * 16 + 16]; a = c[..., 3:4]
    if a.sum(): out[b] = [round(v) for v in (c[..., :3] * a).sum((0, 1)) / a.sum()]
json.dump(out, open(sys.argv[2], 'w'))
