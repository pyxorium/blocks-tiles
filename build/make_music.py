#!/usr/bin/env python3
"""Thunderbird Blocks: the music, composed and rendered in code (CC0).

    python3 make_music.py OUT_DIR [--round 1]

Writes one .ogg per track into OUT_DIR (and a .wav beside it with --wav). Every sound is synthesised here: no samples,
so the music is ours to release as CC0. The same bytes every run (fixed seeds; ffmpeg with bitexact flags).

Round 2 (Dec 6 2026): the six full pieces (2 to 3 minutes) for the tile, grown from round 1's sketches.
Round 1 (Dec 6 2026): six 30-second sketches, three folk and three ambient, to steer the direction before any
full-length piece (claude/classicube-round7-notes.md, M1 to M8).
  Folk:    a plucked harp / kantele, a far-off drone (open Hardanger-fiddle strings), a willow flute (seljefløyte),
           now and then a soft frame drum.
  Ambient: warm slow pads, sparse electric piano or celesta, glassy bells, a little wind.
  One shared room (the reverb) for all six, so Folk and Ambient sit together when the setting is Both.
"""
import argparse
import os
import subprocess
import sys
import wave

import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, sosfilt

SR = 44100
VORBIS_Q = '1'          # about 80 kbit/s stereo: the shipping size (M2: six 2-3 minute tracks in roughly 7 to 9 MB)
NOTE_INDEX = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}


def hz(name):
    """'A4' -> 440.0; 'F#3', 'Bb2'."""
    letter, rest = name[0], name[1:]
    shift = 0
    while rest and rest[0] in '#b':
        shift += 1 if rest[0] == '#' else -1
        rest = rest[1:]
    midi = 12 * (int(rest) + 1) + NOTE_INDEX[letter] + shift
    return 440.0 * 2 ** ((midi - 69) / 12)


def t_axis(dur):
    return np.arange(int(dur * SR)) / SR


def adsr(n, a, d, s, r, sustain_len=None):
    """An envelope n samples long: attack a, decay d to level s, release r (seconds)."""
    env = np.zeros(n)
    A, D, R = int(a * SR), int(d * SR), int(r * SR)
    A = max(A, 1)
    hold_end = n - R if sustain_len is None else min(n, int(sustain_len * SR))
    i = 0
    seg = min(A, n); env[:seg] = np.linspace(0, 1, A, endpoint=False)[:seg]; i = seg
    seg = min(D, max(0, hold_end - i))
    if seg: env[i:i + seg] = np.linspace(1, s, D, endpoint=False)[:seg]; i += seg
    if hold_end > i: env[i:hold_end] = s; i = hold_end
    if i < n:
        start = env[i - 1] if i else s
        env[i:] = start * np.linspace(1, 0, n - i)
    return env


# ---------------------------------------------------------------- instruments (each returns a mono numpy array)

def harp(freq, dur, rng, bright=1.0):
    """A plucked harp / kantele: harmonics that die faster the higher they are, a little inharmonicity, a soft pluck."""
    t = t_axis(dur)
    out = np.zeros_like(t)
    base_decay = 1.6 + 220.0 / freq            # low strings ring longer
    for k in range(1, 14):
        f = freq * k * (1 + 0.00025 * k * k)
        if f > SR * 0.45: break
        amp = (1.0 / k ** 1.15) * (bright ** (k - 1) if bright < 1 else 1) * (1.0 if k % 2 else 0.8)
        decay = base_decay / (1 + 0.55 * (k - 1))
        out += amp * np.sin(2 * np.pi * f * t + rng.uniform(0, 2 * np.pi)) * np.exp(-t / decay)
    # kantele shimmer: a second string a few cents off, quieter
    out += 0.25 * np.sin(2 * np.pi * freq * 1.0025 * t) * np.exp(-t / base_decay)
    pluck = rng.standard_normal(len(t)) * np.exp(-t / 0.004) * 0.15
    out += lfilter(*butter(2, min(0.99, freq * 6 / (SR / 2))), pluck)
    out *= np.minimum(1, t / 0.003)                        # no click
    out *= np.minimum(1, (dur - t) / 0.05).clip(0, 1)
    return out * 0.32


def drone(freqs, dur, rng, level=1.0):
    """Open strings from far off: soft sawtooth-like tones on each pitch, slowly breathing, a little detuned."""
    t = t_axis(dur)
    out = np.zeros_like(t)
    for j, freq in enumerate(freqs):
        for det in (-0.0018, 0.0021):
            f0 = freq * (1 + det)
            for k in range(1, 12):
                if f0 * k > 5000: break
                out += (1.0 / k) * np.exp(-k / 3.5) * np.sin(2 * np.pi * f0 * k * t + rng.uniform(0, 6.28))
    swell = 0.75 + 0.25 * np.sin(2 * np.pi * t / rng.uniform(7, 11) + rng.uniform(0, 6.28))
    env = adsr(len(t), 3.5, 0.1, 1.0, 3.5)
    return out * swell * env * 0.05 * level


def flute(freq, dur, rng, breath=1.0):
    """A wooden / willow flute: a near-sine voice, gentle vibrato that arrives late, breath noise."""
    t = t_axis(dur)
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t) * np.clip((t - 0.35) / 0.4, 0, 1)
    phase = 2 * np.pi * np.cumsum(freq * vib) / SR
    tone = np.sin(phase) + 0.22 * np.sin(2 * phase) + 0.06 * np.sin(3 * phase)
    noise = rng.standard_normal(len(t))
    lo, hi = min(0.95, freq * 1.2 / (SR / 2)), min(0.98, freq * 3.5 / (SR / 2))
    noise = sosfilt(butter(2, [lo, hi], btype='band', output='sos'), noise) * 0.35 * breath
    env = adsr(len(t), 0.09, 0.15, 0.85, min(0.25, dur * 0.4))
    chiff = np.exp(-t / 0.03) * 0.6
    return (tone + noise * (0.5 + chiff)) * env * 0.16


def frame_drum(dur, rng, level=1.0):
    t = t_axis(dur)
    f = 72 + 45 * np.exp(-t / 0.04)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.28)
    skin = sosfilt(butter(2, [300 / (SR / 2), 1800 / (SR / 2)], btype='band', output='sos'), rng.standard_normal(len(t)))
    skin *= np.exp(-t / 0.025) * 0.25
    return (body + skin) * 0.35 * level


def pad(freqs, dur, rng, warmth=5.0, attack=2.5, release=3.5):
    """A warm pad: detuned, softly filtered saw-like tones for each note of a chord."""
    t = t_axis(dur)
    out = np.zeros_like(t)
    for freq in freqs:
        for det in (-0.004, 0.0, 0.0045):
            f0 = freq * (1 + det)
            ph = rng.uniform(0, 6.28)
            for k in range(1, 16):
                if f0 * k > 6000: break
                out += (1.0 / k) * np.exp(-k / warmth) * np.sin(2 * np.pi * f0 * k * t + ph * k)
    lfo = 0.85 + 0.15 * np.sin(2 * np.pi * t / 6.0 + rng.uniform(0, 6.28))
    return out * lfo * adsr(len(t), attack, 0.5, 0.9, release) * 0.022 / max(1, len(freqs)) ** 0.3


def epiano(freq, dur, rng):
    """A soft electric piano: two-operator FM, its brightness fading as the note rings."""
    t = t_axis(dur)
    index = 0.3 + 2.2 * np.exp(-t / 0.35)
    mod = np.sin(2 * np.pi * freq * t)
    tone = np.sin(2 * np.pi * freq * t + index * mod)
    tine = 0.12 * np.sin(2 * np.pi * freq * 7.0 * t) * np.exp(-t / 0.06)
    env = np.exp(-t / (1.4 + 150 / freq)) * np.minimum(1, t / 0.004)
    env *= np.minimum(1, (dur - t) / 0.08).clip(0, 1)
    return (tone + tine) * env * 0.18


def celesta(freq, dur, rng):
    t = t_axis(dur)
    tone = (np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 4.0 * t) * np.exp(-t / 0.25)
            + 0.08 * np.sin(2 * np.pi * freq * 10.1 * t) * np.exp(-t / 0.05))
    env = np.exp(-t / 1.6) * np.minimum(1, t / 0.002) * np.minimum(1, (dur - t) / 0.08).clip(0, 1)
    return tone * env * 0.15


def glass_bell(freq, dur, rng):
    """A glassy bell: inharmonic partials, pairs a hair apart so they shimmer."""
    t = t_axis(dur)
    out = np.zeros_like(t)
    for ratio, amp, decay in ((1.0, 1.0, 4.0), (2.32, 0.5, 2.6), (4.25, 0.3, 1.5), (6.63, 0.18, 0.9), (9.38, 0.1, 0.5)):
        f = freq * ratio
        if f > SR * 0.45: continue
        for det in (0.0, 0.0012 * ratio):
            out += amp * 0.5 * np.sin(2 * np.pi * f * (1 + det) * t + rng.uniform(0, 6.28)) * np.exp(-t / decay)
    out *= np.minimum(1, t / 0.002) * np.minimum(1, (dur - t) / 0.1).clip(0, 1)
    return out * 0.09


def wind(dur, rng, level=1.0):
    """A little air underneath: band-passed noise whose strength drifts slowly."""
    n = int(dur * SR)
    noise = rng.standard_normal(n)
    a = sosfilt(butter(2, [250 / (SR / 2), 900 / (SR / 2)], btype='band', output='sos'), noise)
    b = sosfilt(butter(2, [900 / (SR / 2), 2600 / (SR / 2)], btype='band', output='sos'), rng.standard_normal(n))
    pts = rng.uniform(0.2, 1.0, int(dur / 2) + 3)
    drift = np.interp(np.arange(n) / SR, np.arange(len(pts)) * 2.0, pts)
    drift = lfilter([0.0005], [1, -0.9995], drift) / 1.0 * 1.0
    drift = drift / max(drift.max(), 1e-9)
    return (a * 0.8 + b * 0.25) * drift * 0.05 * level


# ---------------------------------------------------------------- the room and the mix

class Mix:
    def __init__(self, dur):
        self.buf = np.zeros((2, int(dur * SR) + SR * 6))

    def add(self, mono, at, pan=0.0, gain=1.0):
        i = int(at * SR)
        if i >= self.buf.shape[1]: return
        mono = mono[: self.buf.shape[1] - i]
        left, right = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        self.buf[0, i:i + len(mono)] += mono * gain * left
        self.buf[1, i:i + len(mono)] += mono * gain * right


def room_impulse(seconds=2.6, seed=7):
    """The shared room: a soft hall, its tail darkening as it fades (the same for every track)."""
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    ir = np.zeros((2, n))
    decay = np.exp(-6.9 * t / seconds)
    for ch in range(2):
        noise = rng.standard_normal(n) * decay
        early = sosfilt(butter(1, 7000 / (SR / 2), output='sos'), noise)
        late = sosfilt(butter(1, 2200 / (SR / 2), output='sos'), noise)
        w = np.clip(t / 0.6, 0, 1)
        ir[ch] = early * (1 - w) + late * w
        ir[ch, : int(0.012 * SR)] = 0          # a short gap before the room answers
    return ir / np.sqrt((ir ** 2).sum(axis=1, keepdims=True))


def finish(mix, dur, wet=0.28):
    dry = mix.buf
    ir = room_impulse()
    rev = np.stack([fftconvolve(dry[0], ir[0])[: dry.shape[1]], fftconvolve(dry[1], ir[1])[: dry.shape[1]]])
    out = dry * (1 - wet) + rev * wet * 1.6
    n = int(dur * SR)
    out = out[:, :n]
    fade_in, fade_out = int(0.8 * SR), int((2.5 if dur < 60 else 4.0) * SR)
    out[:, :fade_in] *= np.linspace(0, 1, fade_in)
    out[:, -fade_out:] *= np.linspace(1, 0, fade_out) ** 1.5
    # the same loudness for every track (about -22 dBFS RMS), and never above -1.5 dBFS
    rms = np.sqrt(np.mean(out ** 2))
    out *= 10 ** (-22 / 20) / max(rms, 1e-9)
    peak = np.abs(out).max()
    ceiling = 10 ** (-1.5 / 20)
    if peak > ceiling:
        out = np.tanh(out / ceiling) * ceiling
    return out


# ---------------------------------------------------------------- the sketches

def play_line(mix, inst, line, start, beat, rng, pan=0.0, gain=1.0, octave=0, ring=1.6, **kw):
    """line: [(note or None, beats), ...]; each note rings `ring` times its length (plucks and bells ring on)."""
    t = start
    for note, beats in line:
        if note:
            f = hz(note) * 2 ** octave
            mix.add(inst(f, beats * beat * ring + 0.3, rng, **kw), t, pan, gain)
        t += beats * beat
    return t


def folk_far_away(rng):
    """Folk 1, 'Far, far away': D dorian, a slow three-time ballad on the harp over a far-off drone (no flute)."""
    dur, beat = 30.0, 60 / 66
    m = Mix(dur)
    m.add(drone([hz('D2'), hz('A2')], dur + 2, rng), 0.0, 0.0)
    chords = [('D3', 'A3', 'D4', 'F4'), ('C3', 'G3', 'C4', 'E4'), ('G2', 'D3', 'G3', 'B3'), ('D3', 'A3', 'D4', 'F4'),
              ('A2', 'E3', 'A3', 'C4'), ('C3', 'G3', 'C4', 'E4'), ('G2', 'D3', 'G3', 'B3'), ('D3', 'A3', 'D4', 'A4'),
              ('D3', 'A3', 'D4', 'F4'), ('C3', 'G3', 'C4', 'E4'), ('D3', 'A3', 'D4', 'F4')]
    t = 1.2
    for ch in chords:                       # rolled chords, one bar each (three beats)
        for i, note in enumerate(ch):
            m.add(harp(hz(note), 3 * beat + 1.5, rng, bright=0.75), t + i * 0.11, -0.35 + 0.15 * i, 0.55)
        t += 3 * beat
    melody = [(None, 3), ('A4', 2), ('G4', 1), ('F4', 1), ('E4', 1), ('D4', 1), ('E4', 2), ('F4', 1), ('G4', 3),
              ('A4', 2), ('C5', 1), ('B4', 1), ('A4', 1), ('G4', 1), ('A4', 3),
              ('D5', 2), ('C5', 1), ('A4', 2), ('G4', 1), ('F4', 1), ('E4', 1), ('C4', 1), ('D4', 3), (None, 3)]
    play_line(m, harp, melody, 1.2, beat, rng, pan=0.2, gain=1.0, ring=1.3)
    return finish(m, dur)


def folk_willow_flute(rng):
    """Folk 2, 'The willow flute': G mixolydian, the flute's tune over harp broken chords and a drone on G."""
    dur, beat = 30.0, 60 / 84
    m = Mix(dur)
    m.add(drone([hz('G2'), hz('D3')], dur + 2, rng, level=0.8), 0.0)
    pattern = [('G2', 'D3', 'G3', 'B3', 'D4', 'B3', 'G3', 'D3'), ('F2', 'C3', 'F3', 'A3', 'C4', 'A3', 'F3', 'C3'),
               ('G2', 'D3', 'G3', 'B3', 'D4', 'B3', 'G3', 'D3'), ('C3', 'G3', 'C4', 'E4', 'G4', 'E4', 'C4', 'G3')]
    t = 0.8
    for rep in range(3):
        for bar in pattern:
            for i, note in enumerate(bar):
                if t > dur - 2.5: break
                m.add(harp(hz(note), 1.6, rng, bright=0.6), t, -0.4 + 0.1 * (i % 4), 0.42)
                t += beat / 2
    tune = [(None, 4), ('D5', 1.5), ('E5', 0.5), ('F5', 1), ('G5', 1), ('A5', 1.5), ('G5', 0.5), ('F5', 1), ('D5', 1),
            ('C5', 1), ('D5', 1), ('F5', 2), ('D5', 4),
            ('G5', 1.5), ('A5', 0.5), ('Bb5', 1), ('A5', 1), ('G5', 1.5), ('F5', 0.5), ('D5', 2),
            ('F5', 1), ('E5', 0.5), ('D5', 0.5), ('C5', 1), ('A4', 1), ('G4', 4)]
    t = 0.8
    for note, beats in tune:
        if note:
            m.add(flute(hz(note), beats * beat * 0.95, rng), t, 0.25, 1.0)
        t += beats * beat
    return finish(m, dur)


def folk_over_the_ridge(rng):
    """Folk 3, 'Over the ridge': A dorian in six-eight, a soft frame-drum pulse, harp tune, the flute an octave up later."""
    dur, eighth = 30.0, 0.24
    m = Mix(dur)
    m.add(drone([hz('A2'), hz('E3')], dur + 2, rng, level=0.7), 0.0)
    t = 1.0
    bar = 6 * eighth
    nbars = int((dur - 3.5) / bar)
    for b in range(nbars):
        m.add(frame_drum(0.6, rng, 1.0), t + b * bar, -0.1, 0.9)
        m.add(frame_drum(0.6, rng, 0.5), t + b * bar + 3 * eighth, -0.1, 0.9)
        if b % 2 == 1:
            m.add(frame_drum(0.6, rng, 0.3), t + b * bar + 5 * eighth, -0.1, 0.9)
    phrase = [('A4', 2), ('C5', 1), ('E5', 2), ('D5', 1), ('C5', 2), ('B4', 1), ('A4', 3),
              ('G4', 2), ('A4', 1), ('B4', 2), ('D5', 1), ('C5', 2), ('B4', 1), ('G4', 3),
              ('A4', 2), ('C5', 1), ('E5', 2), ('F#5', 1), ('G5', 2), ('E5', 1), ('D5', 3),
              ('C5', 2), ('B4', 1), ('G4', 2), ('B4', 1), ('A4', 6)]
    end = play_line(m, harp, phrase, t, eighth, rng, pan=0.15, gain=0.95, ring=2.0, bright=0.9)
    second = play_line(m, harp, phrase, end, eighth, rng, pan=0.15, gain=0.85, ring=2.0, bright=0.9)
    tt = end
    for note, n8 in phrase:
        if tt > dur - 2.5: break
        if note:
            m.add(flute(hz(note) * 2, n8 * eighth * 0.92, rng, breath=0.8), tt, 0.35, 0.45)
        tt += n8 * eighth
    for i, root in enumerate(['A2', 'G2', 'A2', 'E2'] * 4):            # harp bass on each bar's first beat, two bars each
        tb = t + i * 2 * bar
        if tb > dur - 3: break
        m.add(harp(hz(root), 2.2, rng, bright=0.5), tb, -0.3, 0.6)
    return finish(m, dur)


def ambient_glass_windows(rng):
    """Ambient 1, 'Glass windows': slow pad chords, glassy bells now and then (a nod to the palace's windows)."""
    dur = 30.0
    m = Mix(dur)
    chords = [('F3', 'A3', 'C4', 'E4'), ('A2', 'E3', 'G3', 'C4'), ('D3', 'F3', 'A3', 'E4'), ('C3', 'G3', 'D4', 'E4')]
    for i, ch in enumerate(chords):
        m.add(pad([hz(n) for n in ch], 9.5, rng, warmth=4.5), i * 7.2, 0.0, 1.0)
    bells = ['C6', 'E6', 'G5', 'A5', 'D6', 'C6', 'G6', 'E6', 'A5', 'C6', 'D6']
    t = 2.0
    for i, note in enumerate(bells):
        if t > dur - 4: break
        m.add(glass_bell(hz(note), 5.0, rng), t, rng.uniform(-0.6, 0.6), 0.9)
        t += rng.uniform(1.6, 3.4)
    return finish(m, dur, wet=0.34)


def ambient_haze(rng):
    """Ambient 2, 'Haze': a pad under sparse electric-piano notes, a little wind."""
    dur = 30.0
    m = Mix(dur)
    m.add(wind(dur + 2, rng), 0.0, -0.2)
    chords = [('D3', 'F#3', 'A3', 'C#4'), ('B2', 'D3', 'F#3', 'C#4'), ('G2', 'B2', 'D3', 'F#3'), ('A2', 'D3', 'E3', 'A3')]
    for i, ch in enumerate(chords):
        m.add(pad([hz(n) for n in ch], 9.5, rng, warmth=3.5), i * 7.2, 0.0, 0.9)
    notes = [('F#4', 1.5), ('A4', 2.5), ('E4', 3.0), ('C#5', 1.2), ('B4', 2.8), ('F#4', 3.5),
             ('D5', 1.6), ('A4', 2.2), ('B4', 3.0), ('E4', 2.6), ('A4', 4.0)]
    t = 1.6
    for note, gap in notes:
        if t > dur - 3.5: break
        m.add(epiano(hz(note), 4.0, rng), t, rng.uniform(-0.3, 0.4), 0.9)
        if rng.random() < 0.35:
            m.add(epiano(hz(note) / 2, 3.0, rng), t + 0.02, -0.2, 0.5)
        t += gap
    return finish(m, dur, wet=0.32)


def ambient_moss(rng):
    """Ambient 3, 'Moss': a low pad in C lydian, a celesta motif that comes back changed, a bell or two."""
    dur = 30.0
    m = Mix(dur)
    m.add(wind(dur + 2, rng, level=0.6), 0.0, 0.3)
    chords = [('C2', 'G2', 'D3', 'E3'), ('D2', 'A2', 'F#3', 'C4'), ('C2', 'G2', 'E3', 'B3'), ('A1', 'E2', 'B2', 'E3')]
    for i, ch in enumerate(chords):
        m.add(pad([hz(n) for n in ch], 9.5, rng, warmth=3.0, attack=3.0), i * 7.2, 0.0, 1.1)
    motif = [('G5', 0.45), ('E5', 0.45), ('F#5', 0.9), ('B4', 1.8)]
    for k, start in enumerate((2.0, 9.4, 16.6, 23.0)):
        t = start
        for note, gap in motif:
            f = hz(note) * (2 ** (-2 / 12) if k == 2 else 1)
            m.add(celesta(f, 2.4, rng), t, 0.25 - 0.15 * k, 0.85)
            t += gap
    m.add(glass_bell(hz('B5'), 5.0, rng), 13.0, -0.4, 0.6)
    m.add(glass_bell(hz('E6'), 5.0, rng), 21.0, 0.4, 0.5)
    return finish(m, dur, wet=0.34)



# ---------------------------------------------------------------- round 2: the full pieces (grown from the sketches)

def harp_chords(m, chords, start, bar, rng, gain=0.55, roll=0.11, bright=0.75, ring=1.5, every=None):
    """Rolled harp chords, one per bar (or every `every` seconds)."""
    t = start
    step = every or bar
    for ch in chords:
        if ch:
            for i, note in enumerate(ch):
                m.add(harp(hz(note), step + ring, rng, bright=bright), t + i * roll, -0.35 + 0.15 * i, gain)
        t += step
    return t


def bass_line(m, notes, start, step, rng, gain=0.6):
    t = start
    for n in notes:
        if n: m.add(harp(hz(n), step + 1.5, rng, bright=0.5), t, -0.3, gain)
        t += step
    return t


def flute_line(m, line, start, beat, rng, gain=1.0, pan=0.25, octave=0, legato=0.95, breath=1.0):
    t = start
    for note, beats in line:
        if note:
            m.add(flute(hz(note) * 2 ** octave, beats * beat * legato, rng, breath=breath), t, pan, gain)
        t += beats * beat
    return t


def full_far_away(rng):
    """Folk 1, 'Far, far away' (full): D dorian ballad in three; harp and drone only."""
    beat = 60 / 66
    bar = 3 * beat
    Dm, C, G, Am, F, Bb = ('D3', 'A3', 'D4', 'F4'), ('C3', 'G3', 'C4', 'E4'), ('G2', 'D3', 'G3', 'B3'), \
                          ('A2', 'E3', 'A3', 'C4'), ('F2', 'C3', 'F3', 'A3'), ('Bb2', 'F3', 'Bb3', 'D4')
    A_chords = [Dm, C, G, Dm, Am, C, G, ('D3', 'A3', 'D4', 'A4'), Dm, C]
    melody = [('A4', 2), ('G4', 1), ('F4', 1), ('E4', 1), ('D4', 1), ('E4', 2), ('F4', 1), ('G4', 3),
              ('A4', 2), ('C5', 1), ('B4', 1), ('A4', 1), ('G4', 1), ('A4', 3),
              ('D5', 2), ('C5', 1), ('A4', 2), ('G4', 1), ('F4', 1), ('E4', 1), ('C4', 1), ('D4', 3), (None, 6)]
    answer = [('F4', 2), ('G4', 1), ('A4', 2), ('C5', 1), ('D5', 3), ('C5', 2), ('A4', 1),
              ('G4', 2), ('F4', 1), ('E4', 2), ('G4', 1), ('A4', 3), ('G4', 1), ('F4', 1), ('E4', 1),
              ('D4', 2), ('E4', 1), ('F4', 1), ('E4', 1), ('C4', 1), ('D4', 3), (None, 6)]
    B_chords = [F, C, Bb, F, Dm, Am, Bb, C, F, C, G, ('A2', 'E3', 'A3', 'C#4')]
    B_mel = [('C5', 3), ('A4', 2), ('F4', 1), ('G4', 3), ('E4', 3), ('F4', 2), ('D4', 1), ('F4', 3),
             ('A4', 3), (None, 3), ('D5', 3), ('C5', 2), ('A4', 1), ('Bb4', 3), ('G4', 3),
             ('A4', 2), ('C5', 1), ('D5', 2), ('C5', 1), ('A4', 3), ('G4', 3), ('E4', 3), (None, 3)]
    m = Mix(170)
    t = 0.5
    m.add(drone([hz('D2'), hz('A2')], 166, rng), 0.0)
    # intro: the drone, a lone chord now and then
    for i in (1, 3):
        harp_chords(m, [Dm], t + i * bar, bar, rng, gain=0.4, roll=0.18)
    t += 4 * bar
    # A: the tune
    harp_chords(m, A_chords, t, bar, rng)
    play_line(m, harp, melody, t, beat, rng, pan=0.2, gain=1.0, ring=1.3)
    t += len(A_chords) * bar
    # A': the answer
    harp_chords(m, A_chords, t, bar, rng, gain=0.5)
    play_line(m, harp, answer, t, beat, rng, pan=0.2, gain=1.0, ring=1.3)
    t += len(A_chords) * bar
    # B: the brighter middle
    harp_chords(m, B_chords, t, bar, rng, gain=0.5, bright=0.85)
    play_line(m, harp, B_mel, t, beat, rng, pan=0.15, gain=0.95, ring=1.4, bright=0.9)
    t += len(B_chords) * bar
    # A'': the tune again over a lighter accompaniment (bass and one note)
    light = [(c[0], c[3]) for c in A_chords]
    harp_chords(m, light, t, bar, rng, gain=0.5, roll=0.25)
    play_line(m, harp, melody, t, beat, rng, pan=0.2, gain=1.0, ring=1.4)
    t += len(A_chords) * bar
    # outro
    harp_chords(m, [Dm, C, None, ('D2', 'A2', 'D3', 'F3', 'A3', 'D4')], t, bar, rng, gain=0.45, roll=0.2, ring=4)
    end = t + 4 * bar + 7
    return finish(m, end)


def full_willow_flute(rng):
    """Folk 2, 'The willow flute' (full): G mixolydian; the flute's tune, a second tune, the first again."""
    beat = 60 / 84
    bar = 4 * beat
    P = {'G': ('G2', 'D3', 'G3', 'B3', 'D4', 'B3', 'G3', 'D3'), 'F': ('F2', 'C3', 'F3', 'A3', 'C4', 'A3', 'F3', 'C3'),
         'C': ('C3', 'G3', 'C4', 'E4', 'G4', 'E4', 'C4', 'G3'), 'D': ('D3', 'A3', 'D4', 'F4', 'A4', 'F4', 'D4', 'A3'),
         'Am': ('A2', 'E3', 'A3', 'C4', 'E4', 'C4', 'A3', 'E3')}
    m = Mix(175)

    def pattern(names, start, gain=0.42, thin=False):
        t = start
        for nm in names:
            for i, note in enumerate(P[nm]):
                if not (thin and i % 2):
                    m.add(harp(hz(note), 1.6, rng, bright=0.6), t, -0.4 + 0.1 * (i % 4), gain)
                t += beat / 2
        return t

    tune = [('D5', 1.5), ('E5', 0.5), ('F5', 1), ('G5', 1), ('A5', 1.5), ('G5', 0.5), ('F5', 1), ('D5', 1),
            ('C5', 1), ('D5', 1), ('F5', 2), ('D5', 4),
            ('G5', 1.5), ('A5', 0.5), ('Bb5', 1), ('A5', 1), ('G5', 1.5), ('F5', 0.5), ('D5', 2),
            ('F5', 1), ('E5', 0.5), ('D5', 0.5), ('C5', 1), ('A4', 1), ('G4', 4)]
    tune2_end = [('F5', 1), ('E5', 0.5), ('D5', 0.5), ('C5', 1), ('D5', 1), ('G5', 4)]
    second = [('C6', 2), ('Bb5', 1), ('A5', 1), ('G5', 2), ('F5', 2), ('E5', 1.5), ('F5', 0.5), ('G5', 1), ('C5', 1), ('C5', 4),
              ('D5', 1), ('F5', 1), ('A5', 2), ('G5', 1), ('F5', 1), ('D5', 2), ('F5', 1.5), ('G5', 0.5), ('A5', 1), ('F5', 1), ('D5', 4)]
    t = 0.6
    m.add(drone([hz('G2'), hz('D3')], 95, rng, level=0.8), 0.0)
    # intro: the harp alone
    t = pattern(['G', 'F'], t)
    # A: the tune
    a0 = t
    t = pattern(['G', 'F', 'G', 'C'] * 2, t)
    flute_line(m, tune, a0, beat, rng)
    # A': the tune again, ending up high
    a1 = t
    t = pattern(['G', 'F', 'G', 'C', 'G', 'F', 'C', 'G'], t)
    flute_line(m, tune[:-5] + tune2_end, a1, beat, rng)
    # B: a second tune over C and F, the drone moving to C
    m.add(drone([hz('C3'), hz('G3')], 8 * bar + 6, rng, level=0.6), t - 2)
    b0 = t
    t = pattern(['C', 'F', 'C', 'G', 'Am', 'F', 'D', 'D'], t, gain=0.38)
    flute_line(m, second, b0 + bar, beat, rng, gain=0.95)
    # B': the second tune again, low and quiet, the harp moving on
    b1 = t
    t = pattern(['C', 'F', 'C', 'G', 'Am', 'F', 'D', 'D'], t, gain=0.34, thin=True)
    m.add(drone([hz('C3'), hz('G3')], 8 * bar + 4, rng, level=0.5), b1 - 1)
    flute_line(m, second, b1 + bar, beat, rng, gain=0.8, octave=-1, breath=1.2)
    # A: the tune once more, the harp thinner
    m.add(drone([hz('G2'), hz('D3')], 6 * bar + 10, rng, level=0.8), t - 2)
    a2 = t
    t = pattern(['G', 'F', 'G', 'C', 'G', 'F', 'G', 'G'], t, thin=True)
    flute_line(m, tune, a2, beat, rng, gain=0.95)
    # outro: the harp alone, slowing to a last chord
    t = pattern(['G', 'F'], t, gain=0.32, thin=True)
    harp_chords(m, [('G2', 'D3', 'G3', 'B3', 'D4', 'G4')], t, bar, rng, gain=0.45, roll=0.2, ring=4)
    return finish(m, t + bar + 6)


def full_over_the_ridge(rng):
    """Folk 3, 'Over the ridge' (full): A dorian six-eight; the walk, a turn up the hill, a pause, the walk again."""
    e = 0.24
    bar = 6 * e
    m = Mix(170)
    phrase = [('A4', 2), ('C5', 1), ('E5', 2), ('D5', 1), ('C5', 2), ('B4', 1), ('A4', 3),
              ('G4', 2), ('A4', 1), ('B4', 2), ('D5', 1), ('C5', 2), ('B4', 1), ('G4', 3),
              ('A4', 2), ('C5', 1), ('E5', 2), ('F#5', 1), ('G5', 2), ('E5', 1), ('D5', 3),
              ('C5', 2), ('B4', 1), ('G4', 2), ('B4', 1), ('A4', 6)]
    climb = [('E5', 2), ('G5', 1), ('A5', 2), ('G5', 1), ('E5', 3), ('D5', 3),
             ('C5', 2), ('D5', 1), ('E5', 2), ('G5', 1), ('D5', 6),
             ('E5', 2), ('G5', 1), ('A5', 2), ('B5', 1), ('C6', 2), ('B5', 1), ('A5', 3),
             ('G5', 2), ('E5', 1), ('D5', 2), ('B4', 1), ('E5', 6)]
    plen = sum(n for _, n in phrase) * e

    def drums(start, bars, level=1.0, light=False):
        for b in range(bars):
            tb = start + b * bar
            m.add(frame_drum(0.6, rng, 1.0 * level), tb, -0.1, 0.9)
            if not light: m.add(frame_drum(0.6, rng, 0.5 * level), tb + 3 * e, -0.1, 0.9)
            if b % 2 == 1 and not light: m.add(frame_drum(0.6, rng, 0.3 * level), tb + 5 * e, -0.1, 0.9)
        return start + bars * bar

    def bass(start, roots):
        for i, r in enumerate(roots):
            if r: m.add(harp(hz(r), 2.2, rng, bright=0.5), start + i * 2 * bar, -0.3, 0.6)

    def flute_over(line, start, octave=1, gain=0.45):
        t = start
        for note, n8 in line:
            if note: m.add(flute(hz(note) * 2 ** octave, n8 * e * 0.92, rng, breath=0.8), t, 0.35, gain)
            t += n8 * e

    m.add(drone([hz('A2'), hz('E3')], 166, rng, level=0.7), 0.0)
    t = 0.8
    t = drums(t, 4, 0.8)                                            # intro: the drum alone
    nb = int(round(plen / bar))
    drums(t, nb * 2)                                                 # A: the walk, twice
    bass(t, ['A2', 'G2', 'A2', 'E2'] * (nb // 2))
    play_line(m, harp, phrase, t, e, rng, pan=0.15, gain=0.95, ring=2.0, bright=0.9)
    t2 = t + plen
    play_line(m, harp, phrase, t2, e, rng, pan=0.15, gain=0.85, ring=2.0, bright=0.9)
    flute_over(phrase, t2)
    t3 = t2 + plen                                                   # the third time: the flute leads, harp chords under
    drums(t3, nb, 0.9)
    bass(t3, ['A2', 'G2', 'A2', 'E2'] * (nb // 4 + 1))
    flute_line(m, phrase, t3, e, rng, gain=0.75, pan=0.3)
    harp_chords(m, [('A3', 'C4', 'E4'), ('G3', 'B3', 'D4'), ('A3', 'C4', 'E4'), ('E3', 'G3', 'B3')] * (nb // 8 + 1),
                t3, 2 * bar, rng, gain=0.4, roll=0.08, ring=1.2)
    t = t3 + plen
    cl = sum(n for _, n in climb) * e                                # B: up the hill, the flute leading
    drums(t, int(round(cl / bar)) * 2, 0.85)
    bass(t, ['C3', 'G2', 'C3', 'E2', 'F2', 'G2', 'C3', 'E2'] * 2)
    flute_line(m, [(n, k) for n, k in climb], t, e, rng, gain=0.8, pan=0.3)
    play_line(m, harp, [(n, k) for n, k in climb], t + cl, e, rng, pan=0.1, gain=0.8, ring=2.0, bright=0.9, octave=-1)
    flute_over(climb, t + cl, octave=0, gain=0.5)
    t += 2 * cl
    drums(t, int(round(cl / bar)), 0.75)                              # B again, the harp leading, the flute high and thin
    bass(t, ['C3', 'G2', 'C3', 'E2', 'F2', 'G2', 'C3', 'E2'])
    play_line(m, harp, climb, t, e, rng, pan=0.15, gain=0.9, ring=2.0, bright=0.9)
    flute_over(climb, t, octave=1, gain=0.3)
    t += cl
    t = drums(t, 8, 0.5, light=True)                                  # a pause on the top: drone and soft drum
    harp_chords(m, [('A2', 'E3', 'A3', 'C4', 'E4'), ('G2', 'D3', 'G3', 'B3', 'D4')], t - 8 * bar, 4 * bar, rng,
                gain=0.4, roll=0.2, ring=3)
    drums(t, nb * 2)                                                   # A: the walk again, twice, harp and flute together
    bass(t, ['A2', 'G2', 'A2', 'E2'] * (nb // 2 + 1))
    play_line(m, harp, phrase, t, e, rng, pan=0.15, gain=0.9, ring=2.0, bright=0.9)
    flute_over(phrase, t, gain=0.5)
    play_line(m, harp, phrase, t + plen, e, rng, pan=0.15, gain=0.85, ring=2.0, bright=0.9)
    flute_over(phrase, t + plen, gain=0.45)
    t += 2 * plen
    t = drums(t, 3, 0.6, light=True)                                  # outro
    harp_chords(m, [('A2', 'E3', 'A3', 'C4', 'E4', 'A4')], t, bar, rng, gain=0.5, roll=0.15, ring=4)
    return finish(m, t + 6)


def full_glass_windows(rng):
    """Ambient 1, 'Glass windows' (full): slow pads, bells now and then; a bell tune in the middle."""
    step = 7.2
    chords = [('F3', 'A3', 'C4', 'E4'), ('A2', 'E3', 'G3', 'C4'), ('D3', 'F3', 'A3', 'E4'), ('C3', 'G3', 'D4', 'E4'),
              ('F3', 'A3', 'C4', 'E4'), ('A2', 'E3', 'G3', 'C4'), ('Bb2', 'F3', 'A3', 'D4'), ('C3', 'G3', 'C4', 'D4'),
              ('D3', 'F3', 'A3', 'C4'), ('Bb2', 'D3', 'F3', 'A3'), ('G2', 'D3', 'F3', 'Bb3'), ('C3', 'G3', 'Bb3', 'E4'),
              ('F3', 'A3', 'C4', 'E4'), ('A2', 'E3', 'G3', 'C4'), ('D3', 'F3', 'A3', 'E4'), ('C3', 'G3', 'D4', 'E4'),
              ('Bb2', 'F3', 'A3', 'D4'), ('C3', 'G3', 'C4', 'E4'), ('F2', 'C3', 'A3', 'E4')]
    m = Mix(170)
    for i, ch in enumerate(chords):
        last = i == len(chords) - 1
        m.add(pad([hz(n) for n in ch], 14 if last else 9.5, rng, warmth=4.5, release=6 if last else 3.5), 0.5 + i * step, 0.0, 1.0)
    pent = ['C6', 'D6', 'E6', 'G5', 'A5', 'C6', 'G6', 'E6', 'A5', 'D6']
    t = 3.0
    end_bells = 0.5 + 16 * step
    tune_at, tune_end = 0.5 + 8 * step, 0.5 + 12 * step
    while t < end_bells:
        if tune_at <= t < tune_end:
            t = tune_end
            continue
        m.add(glass_bell(hz(pent[int(rng.integers(len(pent)))]), 5.0, rng), t, rng.uniform(-0.6, 0.6), 0.85)
        t += rng.uniform(2.0, 4.5) if t < 0.5 + 4 * step else rng.uniform(1.6, 3.6)
    tune = [('A5', 2.4), ('C6', 1.2), ('D6', 2.4), ('F6', 3.6), ('E6', 2.4), ('D6', 1.2), ('C6', 3.6),
            ('D6', 2.4), ('A5', 1.2), ('C6', 2.4), ('Bb5', 3.6)]
    t = tune_at + 1.0
    for note, d in tune:
        m.add(glass_bell(hz(note), 6.0, rng), t, 0.2, 1.0)
        m.add(glass_bell(hz(note) / 2, 6.0, rng), t + 0.01, -0.2, 0.35)
        t += d
    return finish(m, 0.5 + len(chords) * step + 8, wet=0.34)


def full_haze(rng):
    """Ambient 2, 'Haze' (full): pads in D, sparse electric piano wandering, wind coming and going."""
    step = 7.2
    cyc1 = [('D3', 'F#3', 'A3', 'C#4'), ('B2', 'D3', 'F#3', 'C#4'), ('G2', 'B2', 'D3', 'F#3'), ('A2', 'D3', 'E3', 'A3')]
    cyc2 = [('E3', 'G3', 'B3', 'D4', 'F#4'), ('G2', 'B2', 'D3', 'F#3'), ('F#2', 'A2', 'D3', 'A3'), ('A2', 'D3', 'E3', 'G3')]
    chords = cyc1 + cyc1 + cyc2 + cyc1 + [('G2', 'B2', 'D3', 'F#3'), ('D3', 'F#3', 'A3', 'E4')]
    m = Mix(170)
    total = 0.5 + len(chords) * step + 8
    m.add(wind(total, rng, level=1.2), 0.0, -0.2)
    for i, ch in enumerate(chords):
        last = i == len(chords) - 1
        m.add(pad([hz(n) for n in ch], 14 if last else 9.5, rng, warmth=3.5, release=6 if last else 3.5), 0.5 + i * step, 0.0, 0.9)
    scale = ['D4', 'E4', 'F#4', 'A4', 'B4', 'D5', 'E5', 'F#5']
    pos = 3
    t = 2.0
    end_notes = 0.5 + (len(chords) - 1) * step
    while t < end_notes:
        pos = int(np.clip(pos + rng.choice([-2, -1, -1, 1, 1, 2]), 0, len(scale) - 1))
        note = scale[pos]
        m.add(epiano(hz(note), 4.5, rng), t, rng.uniform(-0.3, 0.4), 0.9)
        if rng.random() < 0.3:
            m.add(epiano(hz(note) / 2, 3.5, rng), t + 0.02, -0.2, 0.5)
        if rng.random() < 0.15:                                       # now and then a pair
            m.add(epiano(hz(scale[max(0, pos - 2)]), 3.5, rng), t + 0.45, 0.2, 0.7)
        quiet = 0.5 + 8 * step <= t < 0.5 + 10 * step                   # a stretch of mostly wind
        t += rng.uniform(4.5, 7.0) if quiet else rng.uniform(1.4, 3.6)
    m.add(epiano(hz('A4'), 6.0, rng), end_notes + 1.0, 0.1, 0.9)
    m.add(epiano(hz('D4'), 6.0, rng), end_notes + 1.6, -0.1, 0.8)
    return finish(m, total, wet=0.32)


def full_moss(rng):
    """Ambient 3, 'Moss' (full): low pads in C lydian; the celesta motif comes back changed; a bell or two."""
    step = 7.2
    cyc = [('C2', 'G2', 'D3', 'E3'), ('D2', 'A2', 'F#3', 'C4'), ('C2', 'G2', 'E3', 'B3'), ('A1', 'E2', 'B2', 'E3')]
    cyc2 = [('F2', 'C3', 'G3', 'A3'), ('G2', 'D3', 'A3', 'B3'), ('E2', 'B2', 'D3', 'G3'), ('A1', 'E2', 'B2', 'E3')]
    chords = cyc + cyc + cyc2 + cyc + [('C2', 'G2', 'D3', 'E3', 'B3')]
    m = Mix(170)
    total = 0.5 + len(chords) * step + 9
    m.add(wind(total, rng, level=0.6), 0.0, 0.3)
    for i, ch in enumerate(chords):
        last = i == len(chords) - 1
        m.add(pad([hz(n) for n in ch], 15 if last else 9.5, rng, warmth=3.0, attack=3.0, release=7 if last else 3.5), 0.5 + i * step, 0.0, 1.1)
    motif = [('G5', 0.45), ('E5', 0.45), ('F#5', 0.9), ('B4', 1.8)]
    variants = [0, 0, 2, None, -1, 0, None, 3, 2, None, 0, -2, None, 0, 0, None, 0]
    for k, v in enumerate(variants):
        if v is None: continue
        t = 2.0 + k * step
        seq = motif if k % 3 != 2 else motif[::-1]                    # now and then backwards
        for note, gap in seq:
            f = hz(note) * 2 ** (v / 12 if v in (-1, -2) else (v * 2) / 12 if v else 0)
            m.add(celesta(f, 2.6, rng), t, 0.25 - 0.1 * (k % 4), 0.8)
            t += gap * (1.25 if k > 12 else 1.0)                      # slower near the end
    for at, note, pan in ((13.0, 'B5', -0.4), (41.0, 'E6', 0.4), (70.0, 'F#5', -0.3), (99.0, 'B5', 0.3), (124.0, 'G6', 0.0)):
        m.add(glass_bell(hz(note), 5.0, rng), at, pan, 0.55)
    return finish(m, total, wet=0.34)

ROUNDS = {
    '1': [
        ('folk-1-far-away',        'Folk',    'Far, far away',     folk_far_away,        11),
        ('folk-2-willow-flute',    'Folk',    'The willow flute',  folk_willow_flute,    12),
        ('folk-3-over-the-ridge',  'Folk',    'Over the ridge',    folk_over_the_ridge,  13),
        ('ambient-1-glass-windows', 'Ambient', 'Glass windows',     ambient_glass_windows, 21),
        ('ambient-2-haze',         'Ambient', 'Haze',              ambient_haze,         22),
        ('ambient-3-moss',         'Ambient', 'Moss',              ambient_moss,         23),
    ],
    # Round 2 (Dec 6): the full pieces, grown from the sketches the owner approved. The ids are the tile's file names.
    '2': [
        ('folk-1',    'Folk',    'Far, far away',    full_far_away,       31),
        ('folk-2',    'Folk',    'The willow flute', full_willow_flute,   32),
        ('folk-3',    'Folk',    'Over the ridge',   full_over_the_ridge, 33),
        ('ambient-1', 'Ambient', 'Glass windows',    full_glass_windows,  41),
        ('ambient-2', 'Ambient', 'Haze',             full_haze,           42),
        ('ambient-3', 'Ambient', 'Moss',             full_moss,           43),
    ],
}


def write_wav(path, stereo):
    pcm = (np.clip(stereo, -1, 1).T * 32767).round().astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def encode_ogg(wav_path, ogg_path):
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', wav_path,
                    '-fflags', '+bitexact', '-flags:a', '+bitexact', '-map_metadata', '-1',
                    '-c:a', 'libvorbis', '-q:a', VORBIS_Q, ogg_path], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--round', default='1')
    ap.add_argument('--wav', action='store_true', help='keep the .wav files too')
    ap.add_argument('--only', help='render just this track id')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for tid, kind, title, fn, seed in ROUNDS[a.round]:
        if a.only and a.only != tid: continue
        audio = fn(np.random.default_rng(seed))
        wav_path = os.path.join(a.out, tid + '.wav')
        write_wav(wav_path, audio)
        encode_ogg(wav_path, os.path.join(a.out, tid + '.ogg'))
        if not a.wav: os.remove(wav_path)
        peak = 20 * np.log10(np.abs(audio).max())
        print(f'{tid}: {kind}, "{title}", {audio.shape[1] / SR:.1f} s, peak {peak:.1f} dBFS, '
              f'{os.path.getsize(os.path.join(a.out, tid + ".ogg")) // 1024} KB')


if __name__ == '__main__':
    sys.exit(main())
