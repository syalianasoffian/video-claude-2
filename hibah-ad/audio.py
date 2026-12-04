"""Synthesised soundtrack for the 31 s ad: emotive pad + soft piano arpeggio + hook impact,
whooshes on scene cuts, gentle ticks on number count-ups. Writes build/mix_raw.wav."""
import os, wave
import numpy as np

SR = 48000
K = 1.2  # tempo stretch (25 s timeline -> 30 s)
DUR = 30.0
N = int(SR * DUR)
T = np.arange(N) / SR
rng = np.random.default_rng(3)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build")

CUTS = [x * K for x in [3.0, 5.8, 9.4, 12.2, 14.6, 21.4]]
COUNTS = [x * K for x in [3.9, 6.4, 7.45, 12.65, 15.0, 16.4, 17.8, 19.4]]  # count-up starts
HITS = [x * K for x in [0.0, 6.0, 9.95, 14.8, 17.6, 19.2, 21.6]]  # soft accents (big reveals)

def midi(m): return 440 * 2 ** ((m - 69) / 12)

def env_adsr(n, a, r):
    e = np.ones(n); a = int(a * SR); r = int(r * SR)
    if a: e[:a] = np.linspace(0, 1, a) ** 2
    if r: e[-r:] *= np.linspace(1, 0, r) ** 1.5
    return e

def band_noise(n, lo, hi):
    x = rng.standard_normal(n); X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / SR)
    X[(f < lo) | (f > hi)] = 0; y = np.fft.irfft(X, n); return y / (np.abs(y).max() + 1e-9)

L = np.zeros(N); R = np.zeros(N)
def add(sig, t0, gain=1.0, pan=0.0):
    i = int(t0 * SR); j = min(N, i + len(sig)); s = sig[: j - i] * gain
    L[i:j] += s * (1 - max(0, pan)); R[i:j] += s * (1 + min(0, pan))

# chord progression (D major, emotive): Bm G D A | Bm G D A(sus) -> D at end
BAR = DUR / 8
CH = [[47, 59, 62, 66], [43, 59, 62, 67], [50, 57, 62, 66], [45, 57, 61, 64],
      [47, 59, 62, 66], [43, 59, 62, 67], [50, 57, 62, 66], [45, 57, 62, 64]]
for k, ch in enumerate(CH):
    t0 = k * BAR; d = BAR + 1.2; n = int(d * SR); tt = np.arange(n) / SR
    e = env_adsr(n, 1.0, 1.4)
    for v, m in enumerate(ch):
        f = midi(m); sig = np.zeros(n)
        for det in (-0.12, 0.0, 0.13):
            ff = f * 2 ** (det / 12 * 0.1)
            sig += np.sin(2 * np.pi * ff * tt) + .25 * np.sin(4 * np.pi * ff * tt) + .08 * np.sin(6 * np.pi * ff * tt)
        sig *= (1 + .15 * np.sin(2 * np.pi * .25 * tt + v))
        add(sig * e, t0, .018 if v else .03, pan=(-.4, .3, -.2, .4)[v])

# piano-ish arpeggio from 3.4 s (8ths @ 124 bpm)
step = 60 / (124 / K) / 2
t = 0.0; idx = 0
while t < DUR - 1.5:
    ch = CH[min(7, int(t / BAR))]; notes = [ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[2] + 12, ch[1] + 24, ch[3] + 12]
    m = notes[idx % len(notes)]; f = midi(m); n = int(1.6 * SR); tt = np.arange(n) / SR
    sig = (np.sin(2 * np.pi * f * tt) + .35 * np.sin(4 * np.pi * f * tt) * np.exp(-tt * 6) + .12 * np.sin(6 * np.pi * f * tt) * np.exp(-tt * 9))
    sig *= np.exp(-tt * 3.2) * np.minimum(1, tt / .004)
    vel = .05 if idx % 4 == 0 else .032
    if t < 9.4 * K: vel *= .75
    add(sig, t, vel, pan=.35 * np.sin(idx))
    t += step; idx += 1

# soft pulse kick on beats from 12 s for momentum
beat = 60 / (124 / K); t = 9.4 * K
while t < 21.2 * K:
    n = int(.35 * SR); tt = np.arange(n) / SR
    f = 50 + 70 * np.exp(-tt * 30); sig = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9)
    add(sig, t, .16); t += beat

# hook impact (boom + shimmer) and riser into it
n = int(3 * SR); tt = np.arange(n) / SR
boom = np.sin(2 * np.pi * np.cumsum(38 + 90 * np.exp(-tt * 12)) / SR) * np.exp(-tt * 2.2)
add(boom, 0.0, .55)
add(band_noise(int(2.2 * SR), 3000, 12000) * np.exp(-np.arange(int(2.2 * SR)) / SR * 2.5), 0.0, .05)

def whoosh(d=.7):
    n = int(d * SR); x = np.linspace(0, 1, n)
    lo = band_noise(n, 300, 1500); hi = band_noise(n, 1500, 7000)
    sh = np.sin(np.pi * x) ** 2
    return (lo * (1 - x) + hi * x) * sh

for c in CUTS:
    add(whoosh(.7), c - .4, .11, pan=-.3); add(whoosh(.7), c - .38, .11, pan=.3)
for h in HITS[1:]:
    n = int(1.5 * SR); tt = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(45 + 60 * np.exp(-tt * 18)) / SR) * np.exp(-tt * 5)
    bell = sum(np.sin(2 * np.pi * midi(m) * tt) * np.exp(-tt * 2.5) for m in (86, 93)) * .3
    add(s, h, .22); add(bell, h, .045)
for c in COUNTS:  # ticking during count-ups
    for k in range(10):
        n = int(.03 * SR); tt = np.arange(n) / SR
        add(np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt * 260), c + k * .085 * K * (1 + k * .08), .05, pan=.2)

# CTA: gentle rising shimmer + resolving D chord
n = int(3.6 * K * SR); tt = np.arange(n) / SR
for m in (62, 66, 69, 74, 78):
    add(np.sin(2 * np.pi * midi(m) * tt) * env_adsr(n, .8, 2.0), 21.4 * K, .016)

# master fade, soft clip
fade = np.ones(N); fi = int(.05 * SR); fo = int(1.4 * SR)
fade[-fo:] = np.linspace(1, 0, fo)
st = np.stack([L, R], 1) * fade[:, None]
st = np.tanh(st * 1.4) / 1.4
st /= np.abs(st).max() / .9
os.makedirs(OUT, exist_ok=True)
w = wave.open(os.path.join(OUT, "mix_raw.wav"), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((st * 32767).astype(np.int16).tobytes()); w.close()
print("ok")
