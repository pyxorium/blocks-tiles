#!/usr/bin/env python3
"""Thunderbird Blocks: footsteps and block sounds, made in code (CC0).

    python3 make_sounds.py OUT_DIR

Writes the 59 short sounds ClassiCube's web build asks for (its list in src/webclient/Audio_Web.c), as 16-bit mono
WAV files at 22,050 Hz: step_<material>1..4 and dig_<material>1..4 for cloth, grass, gravel, sand, snow, stone and
wood, and dig_glass1..3. ("dig" plays when a block is broken or placed; metal blocks borrow stone.) Every sound is
synthesised here, no samples, so they are ours to release as CC0. The same bytes every run.

Round 1 (Dec 6 2026, claude/classicube-round7-notes.md, M6): a first set to tune on the listening page.
Round 9 (claude/classicube-round9-notes.md, G9): placing a block sometimes sounded "like a splat" (the dig sound, which
ClassiCube plays on placing as well as breaking). --style picks the dig sounds' style (footsteps never change):
  a  as before (the published sounds, byte for byte)
  b  crisper: the short, dry body of the footstep, no low pitch-dropping thump, and a bright click on top
  c  softer: the footstep's body, darker and quieter, and shorter
    python3 make_sounds.py OUT_DIR [--style a|b|c] [--dig-only]
The owner's choice (Dec 8 2026), and the default from round 9 on: CHOSEN below (glass a, wood b, grass b, stone c,
gravel b, sand c, snow c, cloth a). --style a gives the round 7 sounds byte for byte.
"""
import argparse
import os
import sys
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 22050
NO_THUMP = False
STEP_MATERIALS = ['cloth', 'grass', 'gravel', 'sand', 'snow', 'stone', 'wood']
DIG_MATERIALS = STEP_MATERIALS + ['glass']


def band(x, lo, hi, order=2):
    nyq = SR / 2
    lo, hi = max(lo, 20) / nyq, min(hi, nyq * 0.95) / nyq
    return sosfilt(butter(order, [lo, hi], btype='band', output='sos'), x)


def lowpass(x, f, order=2):
    return sosfilt(butter(order, min(f, SR * 0.47) / (SR / 2), output='sos'), x)


def env_exp(n, attack, decay):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(attack, 1e-4)) * np.exp(-t / decay)


def grains(rng, length, count, lo, hi, gdur=(0.004, 0.015), spread_shape=1.0, level=(0.4, 1.0), tail=0.35):
    """Many tiny bursts of filtered noise: crunch, rustle, gravel. spread_shape > 1 crowds them early; later ones are
    quieter (tail: the fraction of the length over which they fade to about a third), so the sound settles."""
    n = int(length * SR)
    out = np.zeros(n + int(0.05 * SR))
    for _ in range(count):
        at = int((rng.random() ** spread_shape) * n)
        d = rng.uniform(*gdur)
        m = int(d * SR)
        f0 = rng.uniform(lo, hi)
        g = band(rng.standard_normal(m), f0 * 0.7, f0 * 1.4) * np.hanning(m) * rng.uniform(*level)
        g *= np.exp(-at / max(1, tail * n))
        out[at:at + m] += g
    return out[:n]


def modes(rng, length, freqs, decays, amps, jitter=0.05):
    """A struck object: a few damped resonances (wood, stone)."""
    n = int(length * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    scale = 1 + rng.uniform(-jitter, jitter)
    for f, d, a in zip(freqs, decays, amps):
        out += a * np.sin(2 * np.pi * f * scale * (1 + rng.uniform(-0.01, 0.01)) * t + rng.uniform(0, 6.28)) * np.exp(-t / d)
    return out


def thump(rng, length, f=90, decay=0.05, level=1.0):
    if NO_THUMP: level = 0.0           # (round 9, style b: no low pitch-dropping thump)
    n = int(length * SR)
    t = np.arange(n) / SR
    fr = f * (1 + 0.6 * np.exp(-t / 0.01))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / decay) * level


def pad_to(x, length):
    n = int(length * SR)
    return np.pad(x, (0, max(0, n - len(x))))[:n]


# ---------------------------------------------------------------- each material

def cloth(rng, dig):
    L = 0.32 if dig else 0.16
    n = int(L * SR)
    body = lowpass(rng.standard_normal(n), 420) * env_exp(n, 0.012, 0.05 if not dig else 0.08)
    rustle = band(rng.standard_normal(n), 300, 1600) * env_exp(n, 0.02, 0.06 if dig else 0.035) * 0.25
    return body + rustle + thump(rng, L, 70, 0.04, 0.4)


def grass(rng, dig):
    L = 0.36 if dig else 0.18
    crunch = grains(rng, L, 70 if dig else 28, 1600, 6000, spread_shape=1.6)
    swish = band(rng.standard_normal(int(L * SR)), 1200, 5000) * env_exp(int(L * SR), 0.01, 0.09 if dig else 0.04) * 0.25
    return crunch + swish + thump(rng, L, 85, 0.035, 0.5 if not dig else 0.3)


def gravel(rng, dig):
    L = 0.4 if dig else 0.2
    crunch = grains(rng, L, 160 if dig else 70, 500, 3800, gdur=(0.003, 0.01), spread_shape=1.4, level=(0.3, 1.0))
    return crunch + thump(rng, L, 95, 0.04, 0.6)


def sand(rng, dig):
    L = 0.38 if dig else 0.18
    n = int(L * SR)
    shh = lowpass(band(rng.standard_normal(n), 250, 3000), 2400) * env_exp(n, 0.03 if dig else 0.015, 0.12 if dig else 0.05)
    fine = grains(rng, L, 40 if dig else 12, 1500, 4000, level=(0.1, 0.3), spread_shape=1.2)
    return shh + fine + thump(rng, L, 75, 0.04, 0.35)


def snow(rng, dig):
    L = 0.36 if dig else 0.2
    n = int(L * SR)
    crunch = grains(rng, L, 60 if dig else 40, 900, 4500, gdur=(0.005, 0.02), spread_shape=1.2, level=(0.4, 1.0))
    crunch = np.tanh(crunch * 2.0) * 0.6                       # packed, compressed
    t = np.arange(n) / SR
    if not dig:                                                 # the squeak of a firm step
        f = rng.uniform(820, 980) * (1 + 0.25 * np.clip(t / 0.08, 0, 1))
        squeak = np.sin(2 * np.pi * np.cumsum(f) / SR) * env_exp(n, 0.02, 0.05) * 0.18
    else:
        squeak = lowpass(rng.standard_normal(n), 1500) * env_exp(n, 0.04, 0.12) * 0.4    # a powdery puff
    return crunch + squeak + thump(rng, L, 80, 0.03, 0.3)


def stone(rng, dig):
    L = 0.34 if dig else 0.14
    n = int(L * SR)
    click = band(rng.standard_normal(n), 2000, 9000) * env_exp(n, 0.0005, 0.006) * 0.8
    ring = modes(rng, L, [430, 1150, 2240, 3480], [0.05, 0.035, 0.02, 0.012], [0.6, 0.4, 0.25, 0.15])
    out = click + ring * (0.6 if not dig else 0.9) + thump(rng, L, 110, 0.03, 0.5)
    if dig:                                                     # a gritty scrape as it comes loose
        out += grains(rng, L, 50, 700, 3200, spread_shape=1.8, level=(0.2, 0.7))
    return out


def wood(rng, dig):
    L = 0.34 if dig else 0.16
    n = int(L * SR)
    knock = modes(rng, L, [190, 480, 980, 1690], [0.09, 0.05, 0.03, 0.018], [1.0, 0.55, 0.3, 0.15], jitter=0.08)
    click = band(rng.standard_normal(n), 1500, 6000) * env_exp(n, 0.0005, 0.004) * 0.4
    out = knock * 0.8 + click
    if dig:                                                     # a dry crack
        out += pad_to(grains(rng, L * 0.6, 25, 900, 3000, gdur=(0.002, 0.006), spread_shape=2.0, level=(0.3, 0.9)), L)
    return out


def glass(rng, dig):
    L = 0.6
    n = int(L * SR)
    crack = band(rng.standard_normal(n), 3000, 10000) * env_exp(n, 0.0005, 0.012)
    out = crack * 0.9
    t = np.arange(n) / SR
    for _ in range(int(rng.integers(16, 26))):                  # shards: little pings, fewer as it settles
        at = int((rng.random() ** 2.2) * (n * 0.8))
        f = rng.uniform(2400, 7500)
        m = n - at
        tt = t[:m]
        out[at:] += np.sin(2 * np.pi * f * tt) * np.exp(-tt / rng.uniform(0.03, 0.14)) * rng.uniform(0.15, 0.5)
    return out


MAKERS = {'cloth': cloth, 'grass': grass, 'gravel': gravel, 'sand': sand, 'snow': snow, 'stone': stone,
          'wood': wood, 'glass': glass}
# loudness targets (RMS of the loud part, dBFS): soft materials quieter than hard ones, as underfoot
LEVELS = {'cloth': -24, 'grass': -21, 'gravel': -20, 'sand': -23, 'snow': -21, 'stone': -19, 'wood': -19, 'glass': -20}


STYLE = 'a'
CHOSEN = {'glass': 'a', 'wood': 'b', 'grass': 'b', 'stone': 'c', 'gravel': 'b', 'sand': 'c', 'snow': 'c', 'cloth': 'a'}

def glass_short(rng):
    """Round 9's glass: a pane set down, a short clink with a few pings rather than a shatter."""
    L = 0.3 if STYLE == 'b' else 0.22
    n = int(L * SR)
    t = np.arange(n) / SR
    out = band(rng.standard_normal(n), 3000, 9000) * env_exp(n, 0.0004, 0.004) * (0.7 if STYLE == 'b' else 0.35)
    for _ in range(int(rng.integers(3, 6))):
        at = int(rng.random() * n * 0.15)
        f = rng.uniform(2600, 5200) if STYLE == 'b' else rng.uniform(1800, 3400)
        tt = t[: n - at]
        out[at:] += np.sin(2 * np.pi * f * tt) * np.exp(-tt / rng.uniform(0.03, 0.07)) * rng.uniform(0.25, 0.5)
    return out if STYLE == 'b' else lowpass(out, 4000)


def restyle(mat, rng, x_step_maker):
    """Round 9's dig styles, made from the material's footstep body (shorter and drier than its old dig sound)."""
    if mat == 'glass':
        return glass_short(rng)
    body = x_step_maker(rng, False)
    n = len(body)
    if STYLE == 'b':
        click = band(rng.standard_normal(n), 2500, 8000) * env_exp(n, 0.0004, 0.005) * 0.6
        out = body + click
        return out[: int(0.2 * SR)]
    # 'c'
    out = lowpass(body, 2600)
    return out[: int(0.16 * SR)]


def finish(x, target_db, dig):
    x = x - x.mean()
    fade = int(0.01 * SR)
    x[-fade:] *= np.linspace(1, 0, fade)
    loud = x[: max(int(0.12 * SR), 1)]
    rms = np.sqrt(np.mean(loud ** 2))
    lift = (2 if dig else 0) if STYLE == 'a' or not dig else (1 if STYLE == 'b' else -3)
    x = x * 10 ** ((target_db + lift) / 20) / max(rms, 1e-9)
    peak = np.abs(x).max()
    ceiling = 10 ** (-1 / 20)
    if peak > ceiling:
        x = np.tanh(x / ceiling) * ceiling
    return x


def write_wav(path, mono):
    pcm = (np.clip(mono, -1, 1) * 32767).round().astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--style', choices=['a', 'b', 'c', 'chosen'], default='chosen')
    ap.add_argument('--dig-only', action='store_true')
    a = ap.parse_args()
    global STYLE, NO_THUMP
    STYLE = a.style
    os.makedirs(a.out, exist_ok=True)
    total = 0
    for kind, mats in ((('dig', DIG_MATERIALS),) if a.dig_only else (('step', STEP_MATERIALS), ('dig', DIG_MATERIALS))):
        for mi, mat in enumerate(mats):
            count = 3 if mat == 'glass' else 4
            for v in range(1, count + 1):
                rng = np.random.default_rng(1000 * (kind == 'dig') + 100 * mi + v)
                dig = kind == 'dig'
                STYLE = CHOSEN[mat] if a.style == 'chosen' else a.style
                NO_THUMP = dig and STYLE == 'b'
                if dig and STYLE != 'a':
                    raw = restyle(mat, rng, MAKERS[mat])
                else:
                    raw = MAKERS[mat](rng, dig)
                NO_THUMP = False
                x = finish(raw, LEVELS[mat], dig)
                path = os.path.join(a.out, f'{kind}_{mat}{v}.wav')
                write_wav(path, x)
                total += os.path.getsize(path)
    print(f'{len(os.listdir(a.out))} sounds, {total // 1024} KB')


if __name__ == '__main__':
    sys.exit(main())
