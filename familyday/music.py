"""Synthesise an original, royalty-free background track for the Family Day reel.

96 BPM (one bar = 2.5 s). Structure (bars):
  0-5   soft cinematic intro: warm pad + slow piano
  6-19  upbeat: piano arpeggios, bass, kick/clap/shaker
  20-25 emotional outro: pad + piano, ending on a held chord
Usage: python3 music.py OUT.wav [total_seconds]
"""
import sys
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt

SR = 44100
BPM = 96
BEAT = 60 / BPM
BAR = BEAT * 4

out_path = sys.argv[1]
total = float(sys.argv[2]) if len(sys.argv) > 2 else 65.0
N = int(SR * (total + 4))
L = np.zeros(N)
R = np.zeros(N)
rng = np.random.default_rng(7)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def add(sig, t0, pan=0.0, gain=1.0):
    i = int(t0 * SR)
    if i >= N:
        return
    sig = sig[: N - i] * gain
    L[i:i + len(sig)] += sig * np.sqrt(0.5 * (1 - pan))
    R[i:i + len(sig)] += sig * np.sqrt(0.5 * (1 + pan))


def piano(note, dur=1.6, vel=0.5):
    t = np.arange(int(SR * dur)) / SR
    f = midi(note)
    s = np.zeros_like(t)
    for k, a in enumerate([1, 0.45, 0.22, 0.12, 0.06, 0.03], 1):
        s += a * np.sin(2 * np.pi * f * k * t * (1 + 0.0004 * k * k)) * np.exp(-t * (1.2 + 0.9 * k))
    att = np.minimum(1, t / 0.004)
    rel = np.minimum(1, (dur - t) / 0.15)
    return s * att * rel * vel


def pad(notes, dur, vel=0.12):
    t = np.arange(int(SR * dur)) / SR
    s = np.zeros_like(t)
    for n in notes:
        for d in (-0.08, 0, 0.08):
            f = midi(n) * 2 ** (d / 12)
            ph = rng.uniform(0, 2 * np.pi)
            # soft saw approximation (few harmonics)
            for k in range(1, 6):
                s += np.sin(2 * np.pi * f * k * t + ph * k) / (k ** 1.6)
    env = np.minimum(1, t / 0.9) * np.minimum(1, (dur - t) / 0.9)
    s = sosfilt(butter(2, 1800, fs=SR, output="sos"), s)
    return s * env * vel / len(notes)


def bass(note, dur, vel=0.35):
    t = np.arange(int(SR * dur)) / SR
    f = midi(note)
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)
    env = np.minimum(1, t / 0.01) * np.exp(-t * 1.5) * np.minimum(1, (dur - t) / 0.05)
    return s * env * vel


def kick(vel=0.7):
    t = np.arange(int(SR * 0.35)) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9) * vel


def clap(vel=0.25):
    t = np.arange(int(SR * 0.25)) / SR
    s = rng.standard_normal(len(t))
    s = sosfilt(butter(2, [900, 4000], btype="band", fs=SR, output="sos"), s)
    env = np.exp(-t * 22) * (1 + 0.6 * (np.sin(2 * np.pi * 90 * t) > 0) * (t < 0.03))
    return s * env * vel


def shaker(vel=0.06):
    t = np.arange(int(SR * 0.08)) / SR
    s = sosfilt(butter(2, 6000, btype="high", fs=SR, output="sos"), rng.standard_normal(len(t)))
    return s * np.exp(-t * 60) * vel


# Key of D major. Progression: D - A - Bm - G  (I V vi IV)
chords = [
    (50, [62, 66, 69]),  # D
    (45, [61, 64, 69]),  # A
    (47, [62, 66, 71]),  # Bm
    (43, [62, 67, 71]),  # G
]
melody = [  # simple uplifting top line, (beat offset, midi) per chord
    [(0, 78), (1.5, 76), (2, 74), (3, 76)],
    [(0, 76), (1.5, 73), (2, 76), (3, 81)],
    [(0, 78), (1.5, 74), (2, 78), (3, 79)],
    [(0, 79), (1, 78), (2, 76), (3, 74)],
]

n_bars = int(np.ceil(total / BAR))
INTRO, UP_END = 6, n_bars - 6  # bar indices
for b in range(n_bars):
    t0 = b * BAR
    root, tri = chords[b % 4]
    section = "intro" if b < INTRO else ("up" if b < UP_END else "outro")
    last = b == n_bars - 1
    pad_dur = BAR * (2.5 if last else 1.15)
    add(pad([n - 12 for n in tri] + tri, pad_dur, 0.16 if section != "up" else 0.10), t0)
    if section in ("intro", "outro"):
        # slow broken chord on piano
        notes = [root + 12] + tri + [tri[1] + 12]
        for i, n in enumerate(notes[:4]):
            add(piano(n, 2.4, 0.32), t0 + i * BEAT, pan=-0.3 + 0.2 * i)
        if section == "outro" or b >= 2:
            for beat, n in melody[b % 4][::2]:
                add(piano(n, 2.4, 0.22), t0 + beat * BEAT, pan=0.2)
        if last:
            for n in [root, root + 12] + tri + [tri[0] + 12]:
                add(piano(n, 5.0, 0.3), t0 + 4 * BEAT if False else t0, pan=0)
    else:
        # upbeat: 8th-note arpeggio, bass, drums
        arp = tri + [tri[0] + 12, tri[2], tri[1], tri[0] + 12, tri[2]]
        for i in range(8):
            add(piano(arp[i] , 0.9, 0.22), t0 + i * BEAT / 2, pan=0.35 if i % 2 else -0.35)
        for beat, n in melody[b % 4]:
            add(piano(n, 1.2, 0.30), t0 + beat * BEAT, pan=0.1)
        add(bass(root - 12, BEAT * 1.5), t0)
        add(bass(root - 12, BEAT * 1.0), t0 + BEAT * 2.5)
        add(bass(root, BEAT * 1.0), t0 + BEAT * 3)
        for k in range(4):
            add(kick(0.65 if b > INTRO else 0.45), t0 + k * BEAT)
            if k % 2:
                add(clap(), t0 + k * BEAT, pan=0.05)
        for k in range(8):
            add(shaker(0.05 + 0.02 * (k % 2)), t0 + k * BEAT / 2, pan=0.5)
    # gentle riser into the upbeat section
    if b == INTRO - 1:
        t = np.arange(int(SR * BAR)) / SR
        nz = sosfilt(butter(2, 3000, btype="high", fs=SR, output="sos"), rng.standard_normal(len(t)))
        add(nz * (t / BAR) ** 2 * 0.05, t0)

# reverb: synthetic exponentially decaying noise impulse response
ir_t = np.arange(int(SR * 2.2)) / SR
irL = rng.standard_normal(len(ir_t)) * np.exp(-ir_t * 3.0)
irR = rng.standard_normal(len(ir_t)) * np.exp(-ir_t * 3.0)
irL[0] = irR[0] = 0
wetL = fftconvolve(L, irL)[:N] * 0.018
wetR = fftconvolve(R, irR)[:N] * 0.018
L, R = L + wetL, R + wetR

mix = np.stack([L, R], 1)[: int(SR * total)]
fade = int(SR * 3)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None] ** 1.5
mix /= np.max(np.abs(mix)) + 1e-9
mix *= 0.89

import wave
with wave.open(out_path, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((mix * 32767).astype("<i2").tobytes())
print("wrote", out_path, f"{total:.1f}s", n_bars, "bars")
