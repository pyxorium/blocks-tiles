"""Thunderbird Blocks: checks a texture pack's animations by ClassiCube's own rules (src/Animations.c at ed047e7)
and the pack animations plan's (claude/blocks-pack-animations-plan.md, PA5).

Usage:
  python3 check_anims.py PACK [PACK ...]     a pack zip, or a tile's .zip.bin (the 8-byte TBLOCKS1 label is skipped)
  python3 check_anims.py --prove PACK         breaks the pack in each way below, one at a time, and shows that
                                              every break is caught (and that the pack itself passes)
  --none   the packs must have no animations at all (for --no-anims builds)

For every line of animations.txt (lines starting # and blank lines skipped, as the game does):
  1. seven numbers, space-separated (TileX TileY FrameX FrameY FrameSize FramesCount TickDelay)
  2. the slot inside the 16 x 16 grid of terrain.png, and no slot animated twice
  3. frame size 16 (one tile of our packs; the game drops a bigger frame with a red chat line)
  4. at least two frames (the game divides by the count), and a delay the plan allows (0 to 20 ticks)
  5. every frame inside animations.png (the game drops the line with a red chat line otherwise)
  6. the first frame equal to the still slot in terrain.png, pixel for pixel (so cards and screenshots look the same)
  7. the loop joins up: the step from the last frame back to the first is no bigger than twice the loop's
     typical step (the middle one of its steps; a bad last frame can't hide by making the step before it big too)
  8. nothing flashes: no frame's average brightness more than 12 (of 255) away from the first frame's
And animations.png must be there whenever animations.txt names a frame (the game warns otherwise).
"""
import io, sys, zipfile, copy
import numpy as np
from PIL import Image

LABEL = b'TBLOCKS1'
T = 16
MAX_BRIGHTNESS_STEP = 12.0
JOIN_ROOM = 2.0


def read_pack(path_or_bytes):
    data = open(path_or_bytes, 'rb').read() if isinstance(path_or_bytes, str) else path_or_bytes
    if data[:8] == LABEL: data = data[8:]
    z = zipfile.ZipFile(io.BytesIO(data))
    return {n: z.read(n) for n in z.namelist()}

def rgba(png_bytes):
    return np.array(Image.open(io.BytesIO(png_bytes)).convert('RGBA'))

def brightness(f):
    """Average brightness of a frame as the eye sees it, counting each pixel by how opaque it is."""
    f = f.astype(np.float64); a = f[..., 3] / 255
    lum = 0.2126 * f[..., 0] + 0.7152 * f[..., 1] + 0.0722 * f[..., 2]
    return float((lum * a).sum() / max(1e-6, a.sum()))

def step(a, b):
    """How different two frames are: the average change per pixel and channel (alpha-weighted colour, and alpha)."""
    a = a.astype(np.float64); b = b.astype(np.float64)
    pa = a[..., :3] * a[..., 3:4] / 255; pb = b[..., :3] * b[..., 3:4] / 255
    return float(np.abs(pa - pb).mean() * 0.75 + np.abs(a[..., 3] - b[..., 3]).mean() * 0.25)


def check(files, none=False):
    """Returns (problems, report lines)."""
    problems, report = [], []
    txt = files.get('animations.txt'); png = files.get('animations.png')
    if none:
        if txt is not None or png is not None:
            problems.append('animations found in a pack that should have none')
        return problems, report
    if txt is None:
        return ['no animations.txt'], report
    if 'terrain.png' not in files:
        return ['no terrain.png'], report
    terrain = rgba(files['terrain.png'])
    if terrain.shape[0] != 256 or terrain.shape[1] != 256:
        problems.append('terrain.png is %dx%d, not 256x256' % (terrain.shape[1], terrain.shape[0]))
    anims = rgba(png) if png is not None else None
    seen = set(); count = 0
    for n, line in enumerate(txt.decode('utf-8').split('\n'), 1):
        line = line.rstrip('\r')
        if not line or line.startswith('#'): continue
        parts = line.split(' ')
        where = 'animations.txt line %d (%s)' % (n, line)
        if len(parts) != 7 or not all(p.isdigit() for p in parts):
            problems.append('%s: not seven whole numbers' % where); continue
        tx, ty, fx, fy, size, frames, delay = (int(p) for p in parts)
        count += 1
        if tx >= 16 or ty >= 16:
            problems.append('%s: slot outside the 16 x 16 grid' % where); continue
        slot = ty * 16 + tx
        if slot in seen: problems.append('%s: slot %d animated twice' % (where, slot))
        seen.add(slot)
        if size != T:
            problems.append('%s: frame size %d, not %d' % (where, size, T)); continue
        if frames < 2: problems.append('%s: %d frames (needs at least 2)' % (where, frames)); continue
        if delay > 20: problems.append('%s: delay %d ticks (more than a second a frame)' % (where, delay))
        if anims is None:
            problems.append('%s: animations.png is missing' % where); continue
        if fx + size * frames > anims.shape[1] or fy + size > anims.shape[0]:
            problems.append('%s: frames reach outside animations.png (%dx%d)' % (where, anims.shape[1], anims.shape[0]))
            continue
        fr = [anims[fy:fy + T, fx + i * T:fx + (i + 1) * T] for i in range(frames)]
        still = terrain[ty * T:(ty + 1) * T, tx * T:(tx + 1) * T]
        if not np.array_equal(fr[0], still):
            problems.append('%s: the first frame is not the still picture of slot %d (%d pixels differ)'
                            % (where, slot, int((fr[0] != still).any(axis=2).sum())))
        steps = [step(fr[i], fr[i + 1]) for i in range(frames - 1)]
        inside = max(steps); typical = float(np.median(steps))
        back = step(fr[-1], fr[0])
        if back > typical * JOIN_ROOM + 0.5:
            problems.append('%s: the loop jumps (last to first %.1f, a typical step %.1f)' % (where, back, typical))
        b0 = brightness(fr[0]); bs = [brightness(f) for f in fr]
        worst = max(bs, key=lambda b: abs(b - b0))
        if abs(worst - b0) > MAX_BRIGHTNESS_STEP:
            problems.append('%s: a frame flashes (brightness %.1f against the first frame\'s %.1f)' % (where, worst, b0))
        report.append('slot %3d: %2d frames x %.2f s = %.2f s a loop; steps %.1f to %.1f, back %.1f; brightness %.1f to %.1f'
                      % (slot, frames, (delay + 1) / 20, frames * (delay + 1) / 20,
                         min(step(fr[i], fr[i + 1]) for i in range(frames - 1)), inside, back, min(bs), max(bs)))
    if count == 0: problems.append('animations.txt names no animations')
    return problems, report


# ---------- --prove: break a good pack in each way and show the check catches it ----------
def rezip(files):
    return files

def breakages(files):
    txt = files['animations.txt'].decode('utf-8')
    lines = txt.split('\n'); first = next(i for i, l in enumerate(lines) if l and not l.startswith('#'))
    p = lines[first].split(' ')
    def with_line(new):
        f = dict(files); ls = list(lines); ls[first] = new; f['animations.txt'] = '\n'.join(ls).encode(); return f
    def with_png(fn):
        f = dict(files); a = rgba(files['animations.png']).copy(); a = fn(a)
        b = io.BytesIO(); Image.fromarray(a, 'RGBA').save(b, 'PNG'); f['animations.png'] = b.getvalue(); return f
    fy = int(p[3]); n = int(p[5])
    def shove_first(a): a[fy + 3, 5, :3] ^= 0x40; return a
    def jump_last(a):           # the last frame mirrored: as bright as ever, but nothing like the first
        a[fy:fy + T, (n - 1) * T:n * T] = a[fy:fy + T, (n - 1) * T:n * T][:, ::-1].copy(); return a
    def flash(a):
        a[fy:fy + T, (n // 2) * T:(n // 2 + 1) * T, :3] = np.minimum(255, a[fy:fy + T, (n // 2) * T:(n // 2 + 1) * T, :3].astype(int) + 90).astype(np.uint8); return a
    no_png = dict(files); del no_png['animations.png']
    return [
        ('six numbers', with_line(' '.join(p[:6]))),
        ('a word in a number', with_line(' '.join(p[:6] + ['four']))),
        ('slot outside the grid', with_line(' '.join(['16'] + p[1:]))),
        ('frame size 32', with_line(' '.join(p[:4] + ['32'] + p[5:]))),
        ('one frame', with_line(' '.join(p[:5] + ['1'] + p[6:]))),
        ('frames outside the picture', with_line(' '.join(p[:5] + ['40'] + p[6:]))),
        ('the same slot twice', with_line(lines[first] + '\n' + lines[first])),
        ('animations.png missing', no_png),
        ('first frame not the still picture', with_png(shove_first)),
        ('the loop jumps', with_png(jump_last)),
        ('a frame flashes', with_png(flash)),
    ]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    none = '--none' in sys.argv
    if '--prove' in sys.argv:
        files = read_pack(args[0])
        probs, _ = check(files)
        ok = not probs
        print('%s the pack itself: %s' % ('PASS' if ok else 'FAIL', 'passes' if ok else '; '.join(probs)))
        for name, broken in breakages(files):
            p, _ = check(broken)
            print('%s broken (%s): %s' % ('PASS' if p else 'FAIL', name, p[0] if p else 'NOT CAUGHT'))
            ok = ok and bool(p)
        print('ALL BREAKS CAUGHT' if ok else 'SOME BREAKS NOT CAUGHT'); sys.exit(0 if ok else 1)
    bad = 0
    for path in args:
        probs, report = check(read_pack(path), none)
        print(('PASS ' if not probs else 'FAIL ') + path)
        for r in report: print('   ' + r)
        for p in probs: print('   problem: ' + p)
        bad += bool(probs)
    sys.exit(1 if bad else 0)

if __name__ == '__main__':
    main()
