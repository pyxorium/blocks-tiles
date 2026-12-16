"""Thunderbird Blocks: draws a pack's animation frames for ClassiCube (animations.png and animations.txt). CC0.

ClassiCube's texture-pack animation (src/Animations.c): each line of animations.txt is
  TileX TileY FrameX FrameY FrameSize FramesCount TickDelay
and the game copies frame after frame from animations.png over that slot of terrain.png, 20 ticks a second, each frame
held TickDelay ticks after it is drawn (so a frame lasts TickDelay + 1 ticks). Every block drawn with the slot moves, in step.

Every animation here is drawn in code from the slot's still picture: the same drawing as make_terrain.py, given a phase
t in [0, 1) that goes once round the loop. At t = 0 every change is zero, so the first frame IS the still picture
(build() checks it pixel for pixel), and every change is a whole number of turns, so the loop joins up.
The plan's rules (claude/blocks-pack-animations-plan.md, PA4 and PA5): slow and small; water shimmers in place with no
overall direction; no frame much brighter than the rest.

Which animations a pack has: make_pack.py's THEMES, each theme's 'anims' list ({'kind', 'slot', 'frames', 'delay', ...}).
Kinds: 'water' (14), 'lava' (30), 'flame' (sprites: the torch 96, fire 38), 'glow' (sprites: the lantern and garden
lamp 96, only the light inside breathes), 'pane' (97), 'pane_edge' (98, only if the look rounds want it).

From Python (make_pack.py calls this after make_terrain.build): make_anims.build(theme_anims) gives (png_array, txt).
"""
import math
import numpy as np
import make_terrain as mt

T = 16
TAU = 2 * math.pi


# ---------- helpers ----------
def turn(t, k=1, phase=0.0):
    """A change that is zero at t = 0 and comes back to zero after a whole turn: sin(k*2*pi*t + phase) - sin(phase)."""
    return np.sin(k * TAU * t + phase) - np.sin(phase)

def turn_c(t, k=1, phase=0.0):
    return np.cos(k * TAU * t + phase) - np.cos(phase)

def value_noise_at(seed, cell, t, stir, size=T):
    """make_terrain.value_noise with its control points stirred: each one leans, on its own beat, part of the way
    towards a second noise of the same kind and back (stir = how far, in radians of a blend that keeps the noise's
    brightness and contrast), so the patches between them swell and shrink in place: no direction, nothing folds.
    At t = 0 it gives value_noise's own numbers exactly."""
    r = mt.rng(seed)
    n = size // cell
    g = r.random((n, n))
    if stir:
        r2 = mt.rng(seed + 500)
        g2 = r2.random((n, n)); beat = TAU * r2.random((n, n))
        ang = stir * turn(t, 1, beat)
        g = 0.5 + (g - 0.5) * np.cos(ang) + (g2 - 0.5) * np.sin(ang)
    ys, xs = np.mgrid[0:size, 0:size] / cell
    x0 = np.floor(xs).astype(int); y0 = np.floor(ys).astype(int)
    fx = xs - x0; fy = ys - y0
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    x1 = (x0 + 1) % n; y1 = (y0 + 1) % n; x0 %= n; y0 %= n
    a = g[y0, x0] * (1 - fx) + g[y0, x1] * fx
    b = g[y1, x0] * (1 - fx) + g[y1, x1] * fx
    return a * (1 - fy) + b * fy

def mix_noise_at(seed, w, t, stir):
    """make_terrain.mix_noise with its two smooth layers stirred (value_noise_at); the single-pixel grain stays put, and the
    numbers are scaled by the still picture's own range, so t = 0 gives mix_noise exactly."""
    if mt.P is not None and mt.P.get('calm'):
        w = (0.6, 0.34, 0.06)
    grain = mt.rng(seed + 2).random((T, T))
    v0 = w[0] * mt.value_noise(seed, 8) + w[1] * mt.value_noise(seed + 1, 4) + w[2] * grain
    lo, hi = v0.min(), v0.max()
    v = w[0] * value_noise_at(seed, 8, t, stir) + w[1] * value_noise_at(seed + 1, 4, t, stir) + w[2] * grain
    v = v - (v.mean() - v0.mean())                 # the tile as a whole stays as bright as the still picture
    return np.clip((v - lo) / max(1e-6, hi - lo), 0, 1)

def wrapped_bump(cx, cy, sigma):
    """A soft round bump centred at (cx, cy), wrapping round the tile edges (so the tile still tiles)."""
    ys, xs = np.mgrid[0:T, 0:T] + 0.5
    ddx = (xs - cx + T / 2) % T - T / 2; ddy = (ys - cy + T / 2) % T - T / 2
    return np.exp(-(ddx * ddx + ddy * ddy) / (2 * sigma * sigma))

def glint(seed, t, size=0.16, sigma=2.2):
    """A soft glint that wanders round a closed loop over the tile and fades out at t = 0 (so it adds nothing there)."""
    r = mt.rng(seed + 300)
    ax, ay, px, py, cx, cy = r.random(6)
    x = cx * T + (3 + 3 * ax) * math.sin(TAU * t + px * TAU)
    y = cy * T + (3 + 3 * ay) * math.sin(2 * TAU * t + py * TAU)
    return size * (0.5 - 0.5 * math.cos(TAU * t)) * wrapped_bump(x, y, sigma)

def ladder_colour(heat, ladder_cols):
    """Heat (a number along the ladder: 0 = the first colour, 1 = the second, ...) to an RGB colour, blended
    between the ladder's colours and held at its ends. Whole numbers give the ladder's colours exactly."""
    n = len(ladder_cols)
    h = np.clip(heat, 0, n - 1)
    i0 = np.floor(h).astype(int); i1 = np.minimum(i0 + 1, n - 1); f = (h - i0)[..., None]
    cols = np.array(ladder_cols)
    return cols[i0] * (1 - f) + cols[i1] * f


# ---------- the kinds ----------
def water_frame(a, t):
    P = mt.P; seed = 13; stir = a.get('stir', 0.25)
    if P.get('water_style') == 'calm':                              # Mandala: calm patches and ripple marks
        v0 = mt.value_noise(seed, 8) * 0.6 + mt.value_noise(seed + 1, 4) * 0.4
        lo, hi = v0.min(), v0.max()
        v = value_noise_at(seed, 8, t, stir) * 0.6 + value_noise_at(seed + 1, 4, t, stir) * 0.4
        v = v - (v.mean() - v0.mean())
        v = np.clip((v - lo) / max(1e-6, hi - lo) + glint(seed, t, a.get('glint', 0.16)), 0, 1)
        img = mt.ramp(v, P['water'])
        r = mt.rng(seed + 7)
        marks = [[(0, 0), (1, 0), (2, 1)], [(0, 1), (1, 0), (2, 0)], [(0, 0), (1, 1), (1, 2)], [(1, 0), (0, 1), (0, 2)]]
        for i in range(P.get('water_ripples', 7)):
            m = marks[i % len(marks)]
            x0, y0 = int(r.integers(0, T)), int(r.integers(0, T))
            ph = TAU * ((i * 0.37) % 1)                            # each mark drifts round its own small circle
            ox = int(math.floor(a.get('mark_drift', 1.4) * turn_c(t, 1, ph) + 0.5))
            oy = int(math.floor(a.get('mark_drift', 1.4) * turn(t, 1, ph) + 0.5))
            for ddx, ddy in m:
                img[(y0 + ddy + oy) % T, (x0 + ddx + ox) % T, :3] = mt.hexc(P['water_ripple'])[:3]
        img[..., 3] = P.get('water_alpha_calm', 200)
        return img
    v = np.clip(mix_noise_at(seed, (0.55, 0.3, 0.15), t, stir) + glint(seed, t, a.get('glint', 0.16)), 0, 1)
    return mt.ramp(v, P['water']) * np.array([1, 1, 1, P.get('water_alpha', 0.75)])

def lava_frame(a, t):
    P = mt.P; seed = 14
    v = mix_noise_at(seed, (0.55, 0.3, 0.15), t, a.get('stir', 0.3))
    # bubbles: a few soft spots that swell and sink, each on its own beat (two beats a loop, so it reads as bubbling)
    r = mt.rng(seed + 60)
    for i in range(a.get('bubbles', 4)):
        x, y, ph = r.random() * T, r.random() * T, r.random() * TAU
        v = v + a.get('bubble', 0.14) * turn(t, 2 if i % 2 else 1, ph) * wrapped_bump(x, y, 1.6)
    return mt.ramp(np.clip(v, 0, 1), P['lava'])

def sprite_rows(name):
    s = mt.P['sprites'][name]; return s['rows'], s['palette']

def flame_frame(a, t):
    """A flame sprite (the torch's tip, the fire block): the colours sit on a heat ladder (dark to bright); a heat wave
    climbs the flame and the top rows sway a pixel. Pixels not on the ladder (the torch's stick) stay as they are."""
    rows, pal = sprite_rows(a['sprite'])
    ladder = a['ladder']; cols = [mt.hexc(pal[c])[:3] for c in ladder]
    still = mt.sprite_from(rows, pal)
    img = np.zeros((T, T, 4))
    ys, xs = np.mgrid[0:T, 0:T]
    # heat for each flame pixel, and its change: a wave that climbs (phase by height) plus a little warmth for all
    heat = np.full((T, T), -1.0)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in ladder: heat[y, x] = ladder.index(ch)
    phase = TAU * (a.get('climb', 1.0) * (T - ys) / T) + 0.6 * xs
    dh = a.get('flicker', 0.5) * turn(t, 1, phase) + a.get('warm', 0.25) * turn(t, 1, 0.0)
    # the non-flame pixels first
    flame = heat >= 0
    img[~flame] = still[~flame]
    # the sway: rows above sway_to shift sideways by a whole pixel at most, more at the very top
    top = a.get('sway_to', 4)
    first = min([y for y, row in enumerate(rows) if any(c in ladder for c in row)] or [0])
    for y in range(T):
        sh = 0
        if y < top:
            w = (top - y) / max(1, top - first)
            sh = int(math.floor(a.get('sway', 1.0) * w * turn(t, 1, a.get('sway_phase', 0.0)) + 0.5))
        for x in range(T):
            if not flame[y, x]: continue
            nx = x + sh
            if 0 <= nx < T and (img[y, nx, 3] == 0 or flame[y, nx]):
                img[y, nx, :3] = ladder_colour(heat[y, x] + dh[y, x], cols)
                img[y, nx, 3] = still[y, x, 3]
    return img

def glow_frame(a, t):
    """A lamp sprite: only the light inside breathes (warmer and cooler, a little); the frame and post stay still."""
    rows, pal = sprite_rows('light')
    ladder = a['ladder']; cols = [mt.hexc(pal[c])[:3] for c in ladder]
    img = mt.sprite_from(rows, pal)
    ys, xs = np.mgrid[0:T, 0:T]
    dh = a.get('breathe', 0.45) * turn(t, 1, 0.0) + a.get('flicker', 0.2) * turn(t, 2, 0.9 * ys + 0.5 * xs)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in ladder:
                img[y, x, :3] = ladder_colour(ladder.index(ch) + dh[y, x], cols)
    return img

def pane_frame(a, t):
    """make_terrain.pane_face with life: the middle glow rises and falls, the soft light shifts a little back and
    forth, the specks fade out and in on their own beats, and a few more specks come and go between them."""
    P = mt.P; seed = 28
    v = mt.mix_noise(seed, (0.5, 0.35, 0.15))
    ys, xs = np.mgrid[0:T, 0:T] + 0.5
    glow0 = 1 - np.hypot(xs - 8, ys - 8) / 11.5
    glow = glow0 * (1 + a.get('glow', 0.18) * turn(t, 1, 0.0))
    wave = 0.5 + 0.5 * np.sin((xs + ys) * 0.7 + v * 3.0 + a.get('drift', 0.6) * turn(t, 1, 0.0))
    img = mt.ramp(np.clip(0.45 * v + 0.35 * wave + 0.3 * glow - 0.1, 0, 1), P['pane'])
    img[..., 3] = np.clip(P['pane_alpha'] + 40 * glow, 0, 255)
    sp = mt.hexc(P['pane_sparkle'], 235)
    r = mt.rng(seed + 5)
    for i in range(P.get('pane_sparkles', 6)):                    # the still picture's specks: full at t = 0
        x, y = r.integers(1, T - 1, 2)
        b = 0.5 + 0.5 * math.cos(TAU * t * (1 + i % 2) + 0.0)
        img[y, x] = img[y, x] * (1 - b) + sp * b
    r2 = mt.rng(seed + 77)
    for i in range(a.get('extra_specks', 5)):                     # more specks: none at t = 0
        x, y = r2.integers(1, T - 1, 2)
        b = 0.5 - 0.5 * math.cos(TAU * t * (1 + (i + 1) % 2))
        img[y, x] = img[y, x] * (1 - b) + sp * b
    return img

def pane_edge_frame(a, t):
    P = mt.P; seed = 29
    v = mix_noise_at(seed, (0.3, 0.3, 0.4), t, a.get('stir', 0.25))
    img = mt.ramp(v * 0.5 + 0.4, P['pane_edge'])
    img[..., 3] = 230
    return img

KINDS = {'water': water_frame, 'lava': lava_frame, 'flame': flame_frame, 'glow': glow_frame,
         'pane': pane_frame, 'pane_edge': pane_edge_frame}


# ---------- build ----------
def frames_for(a):
    """All the frames of one animation, as uint8 16 x 16 x 4 arrays. Frame 0 is the still picture from the atlas."""
    still = mt.get(a['slot']).astype(np.uint8)
    f0 = np.clip(KINDS[a['kind']](a, 0.0), 0, 255).astype(np.uint8)
    if not np.array_equal(f0, still):
        raise SystemExit('make_anims: %s (slot %d) at t = 0 is not the still picture (%d pixels differ)'
                         % (a['kind'], a['slot'], int((f0 != still).any(axis=2).sum())))
    out = [still]
    for i in range(1, a['frames']):
        out.append(np.clip(np.round(KINDS[a['kind']](a, i / a['frames'])), 0, 255).astype(np.uint8))
    return out

def build(anims, theme_name):
    """After make_terrain.build: the animations.png array (one row of frames per animation) and animations.txt."""
    width = T * max(a['frames'] for a in anims)
    png = np.zeros((T * len(anims), width, 4), dtype=np.uint8)
    lines = ['# Thunderbird Blocks pack animations (theme: %s), drawn from code; CC0 like the rest of the pack.' % theme_name,
             '# ClassiCube reads: TileX TileY FrameX FrameY FrameSize FramesCount TickDelay (20 ticks a second;',
             '# each frame shows for TickDelay + 1 ticks). The first frame of each row is the slot\'s still picture.']
    for row, a in enumerate(anims):
        for i, f in enumerate(frames_for(a)):
            png[row * T:(row + 1) * T, i * T:(i + 1) * T] = f
        lines.append('# %s, slot %d: %d frames, %.2f s each, %.2f s a loop' % (
            a['kind'] + (' (%s)' % a['sprite'] if 'sprite' in a else ''), a['slot'], a['frames'],
            (a['delay'] + 1) / 20, a['frames'] * (a['delay'] + 1) / 20))
        lines.append('%d %d 0 %d %d %d %d' % (a['slot'] % 16, a['slot'] // 16, row * T, T, a['frames'], a['delay']))
    return png, '\n'.join(lines) + '\n'
