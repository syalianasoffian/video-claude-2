"""Original background score (synthesised, royalty-free) + ducked mix with the cleaned voice.
Mood follows the story: calm/curious -> tension at the heart attack -> warm & hopeful at the solution.
Writes build/jantung/music.wav and build/jantung/final_mix.wav."""
import json, os, subprocess, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'build', 'jantung'); SR = 48000
D = json.load(open(os.path.join(B, 'words.json'))); W = D['words']; DUR = D['duration']
find = lambda txt: next(w['s'] for w in W if w['w'].lower().startswith(txt))
T_HIT = find('tiba')            # "tiba-tiba" -> heart attack
T_SOL = find('jadi')            # "Jadi dua perkara..." -> solution
T_END = W[-1]['e']
n = int(DUR * SR); t = np.arange(n) / SR
rng = np.random.default_rng(3)
L = np.zeros(n); Rr = np.zeros(n)

def midi(m): return 440 * 2 ** ((m - 69) / 12)
def env_seg(a, b, att=.4, rel=.6):
    e = np.zeros(n); i0, i1 = int(a * SR), min(n, int(b * SR))
    if i1 <= i0: return e
    x = t[i0:i1] - a; e[i0:i1] = np.minimum(1, x / att) * np.minimum(1, np.maximum(0, (b - t[i0:i1]) / rel))
    return e
def addst(sig, pan=0.0, g=1.0):
    global L, Rr
    L += sig * g * np.cos((pan + 1) * np.pi / 4); Rr += sig * g * np.sin((pan + 1) * np.pi / 4)
def lp(x, fc):  # one-pole low-pass, applied twice
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); z = 0.0
    for _ in range(2):
        for i in range(len(x)):
            z = (1 - a) * x[i] + a * z; y[i] = z
        x = y.copy()
    return y

BEAT = 60 / 92; BAR = 4 * BEAT
# chord tables (midi notes)
CH = {'Am': [57, 60, 64], 'F': [53, 57, 60], 'C': [48, 55, 60, 64], 'G': [55, 59, 62], 'Dm': [50, 57, 62], 'E': [52, 56, 59], 'Em': [52, 55, 59]}
A_PROG = ['Am', 'F', 'C', 'G']; C_PROG = ['C', 'G', 'Am', 'F']

def pad_note(m, a, b, g, bright=1.0):
    f = midi(m); i0, i1 = int(a * SR), min(n, int(b * SR)); x = t[i0:i1]
    if i1 <= i0: return
    s = sum(np.sin(2 * np.pi * f * (1 + d) * x + ph) for d, ph in [(-.004, 0), (.0, 1.3), (.005, 2.1)]) / 3
    s += .25 * bright * np.sin(2 * np.pi * 2 * f * x) + .1 * bright * np.sin(2 * np.pi * 3 * f * x)
    e = env_seg(a, b, .9, 1.1)[i0:i1]
    sig = np.zeros(n); sig[i0:i1] = s * e
    addst(sig, -.3, g * .55); addst(np.roll(sig, int(.012 * SR)), .3, g * .55)

def pluck(m, a, g, pan, dec=.45):
    f = midi(m); i0 = int(a * SR); i1 = min(n, i0 + int(1.6 * SR))
    if i0 >= n: return
    x = t[i0:i1] - a; e = np.exp(-x / dec) * np.minimum(1, x / .004)
    s = (np.sin(2 * np.pi * f * x) + .35 * np.sin(2 * np.pi * 2 * f * x) * np.exp(-x / .15) + .12 * np.sin(2 * np.pi * 3 * f * x) * np.exp(-x / .08)) * e
    sig = np.zeros(n); sig[i0:i1] = s; addst(sig, pan, g)

def sub(m, a, b, g):
    f = midi(m - 12); i0, i1 = int(a * SR), min(n, int(b * SR)); x = t[i0:i1]
    sig = np.zeros(n); sig[i0:i1] = np.sin(2 * np.pi * f * x) * env_seg(a, b, .08, .3)[i0:i1]; addst(sig, 0, g)

def thump(a, g, f0=58):
    i0 = int(a * SR); i1 = min(n, i0 + int(.5 * SR)); x = t[i0:i1] - a
    ph = 2 * np.pi * (f0 * x + 40 * (1 - np.exp(-x / .03)) * .03)
    sig = np.zeros(n); sig[i0:i1] = np.sin(ph) * np.exp(-x / .12) * np.minimum(1, x / .003); addst(sig, 0, g)

def section(a, b, prog, arp, bright, g):
    k = 0; s = a
    while s < b:
        e = min(b, s + BAR); ch = CH[prog[k % len(prog)]]
        for m in ch: pad_note(m, s - .2, e + .5, g * .22, bright)
        sub(ch[0] - 12 if ch[0] > 50 else ch[0], s, e, g * .28)
        if arp:
            pat = [0, 1, 2, 1, 2, 3, 2, 1]
            notes = [ch[i % len(ch)] + 12 * (1 + i // len(ch)) for i in range(4)]
            for j in range(8):
                tt = s + j * BEAT / 2
                if tt < b - .05: pluck(notes[pat[j]], tt, g * arp * (1 if j % 2 == 0 else .7), -.4 + .8 * (j % 4) / 3)
        k += 1; s = e

# cover hook: low boom + airy swell
thump(0.0, .9, 46)
m1 = int(1.2 * SR); sw = rng.standard_normal(m1) * env_seg(0, 1.05, 1.0, .08)[:m1]; addst(np.pad(lp(sw, 1800), (0, n - m1)), 0, .25)
# A: curious / reflective
section(0.9, T_HIT - .1, A_PROG, .32, .8, 1.0)
# B: tension — dark low pad + heartbeat, arp off
for m in [45, 52, 57]: pad_note(m, T_HIT - .3, T_SOL + .3, .26, .3)
hb = T_HIT
while hb < T_SOL - 1.0:
    fade = 1 - .6 * (hb - T_HIT) / max(1, T_SOL - T_HIT)
    thump(hb, .5 * fade); thump(hb + .22, .32 * fade); hb += .86
# C: warm & hopeful
section(T_SOL - .2, DUR, C_PROG, .38, 1.0, 1.05)
for i, m in enumerate([72, 76, 79, 84]): pluck(m, T_SOL - .2 + i * .09, .22, -.3 + .2 * i, .9)   # sparkle on the turn

# simple stereo reverb: FFT convolution with decaying noise IR
def reverb(x, sec=1.6, seed=1):
    ir = np.random.default_rng(seed).standard_normal(int(sec * SR)) * np.exp(-np.arange(int(sec * SR)) / SR / (sec / 5))
    ir[:int(.02 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum())
    N = 1 << int(np.ceil(np.log2(len(x) + len(ir))))
    return np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:len(x)]
L = L + .35 * reverb(L, 1.6, 1); Rr = Rr + .35 * reverb(Rr, 1.6, 2)
m = np.stack([L, Rr], 1)
m *= np.minimum(1, np.maximum(0, (DUR - t) / 1.6))[:, None]           # fade out at the end
m /= np.abs(m).max() + 1e-9
m.astype(np.float32).tofile(os.path.join(B, 'music.f32'))

# ---- ducked mix ----
v = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(B, 'voice.wav'), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                                 capture_output=True, check=True).stdout, dtype=np.float32).reshape(-1, 2)[:n]
v = np.pad(v, ((0, n - len(v)), (0, 0)))
hop = int(.01 * SR); vr = np.array([np.sqrt((v[i:i + 2 * hop, 0] ** 2).mean()) for i in range(0, n, hop)])
act = (20 * np.log10(vr + 1e-9) > -40).astype(float)
sm = np.zeros_like(act); z = 0.0
for i, a_ in enumerate(act):      # attack 30 ms, release 450 ms
    z = z + (a_ - z) * (1 - np.exp(-1 / (3 if a_ > z else 45))); sm[i] = z
# look-ahead 60 ms so the duck lands before the first syllable
sm = np.maximum(sm, np.concatenate([sm[6:], np.zeros(6)]))
duck_db = -9.0 * sm
base_db = np.where(np.arange(len(sm)) * .01 < 1.0, -7.0, -16.0)    # louder during the 1-s cover hook
g = 10 ** ((base_db + duck_db) / 20); g = np.interp(np.arange(n), np.arange(len(g)) * hop, g)
mix = v + m * g[:, None]
mix.astype(np.float32).tofile(os.path.join(B, 'mix.f32'))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', os.path.join(B, 'mix.f32'),
                '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', str(SR), os.path.join(B, 'final_mix.wav')], check=True)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', os.path.join(B, 'music.f32'),
                os.path.join(B, 'music.wav')], check=True)
sp = sm > .5
print(f'hit {T_HIT:.2f} sol {T_SOL:.2f}; music under speech {20*np.log10(np.sqrt(((m*g[:,None])[np.repeat(sp, hop)[:n]]**2).mean())):.1f} dBFS, '
      f'voice {20*np.log10(np.sqrt((v[np.repeat(sp, hop)[:n]]**2).mean())):.1f} dBFS')
