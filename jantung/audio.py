"""Clean the narration: denoise, lift quiet words, shorten pauses, loudness-normalise.
Writes build/jantung/voice.wav and build/jantung/words.json (word times in the cleaned audio,
shifted by COVER seconds so they line up with the final video)."""
import json, subprocess, numpy as np, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'build'); OUT = os.path.join(B, 'jantung'); os.makedirs(OUT, exist_ok=True)
SR = 48000; COVER = 1.0; ENDCARD = 3.0; TAIL = 0.6 + ENDCARD   # 3-s follow/CTA end card after the narration

def ff(args, data=None):
    return subprocess.run(['ffmpeg', '-v', 'error', '-y'] + args, input=data, capture_output=True, check=True).stdout

# 1) denoise + EQ, decode to float
pre = ff(['-i', os.path.join(B, 'jantung.m4a'), '-af',
          'highpass=f=85,afftdn=nr=14:nf=-48:tn=1,equalizer=f=200:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1.2:g=3',
          '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'])
a = np.frombuffer(pre, dtype=np.float32).copy()

# 1b) breath removal: unvoiced, low-level, non-sibilant runs (centroid < 4 kHz) are muted
def breath_regions():
    x = np.frombuffer(open(os.path.join(B, 'j16.wav'), 'rb').read()[44:], dtype='int16').astype(float) / 32768
    sr, H, N = 16000, 160, 480; F = []
    win_ = np.hanning(N); f = np.fft.rfftfreq(N, 1 / sr)
    for i in range(0, len(x) - N, H):
        y = x[i:i + N]; r = 20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9)
        X = np.abs(np.fft.rfft(y * win_)); cen = (X * f).sum() / (X.sum() + 1e-9)
        y = y - y.mean(); ac = np.correlate(y, y, 'full')[N - 1:]; v = (ac[40:230] / (ac[0] + 1e-9)).max()
        F.append((r, cen, v))
    F = np.array(F); pk = np.percentile(F[:, 0], 95)
    seed = (F[:, 0] > -54) & (F[:, 0] < pk - 14) & (F[:, 2] < 0.4) & (F[:, 1] < 4000)
    soft = (F[:, 0] < pk - 14) & (F[:, 2] < 0.42)          # where a breath may extend to
    out, i = [], 0
    while i < len(seed):
        if seed[i]:
            j = i
            while j < len(seed) and seed[j]: j += 1
            if j - i >= 8 and F[i:j, 1].mean() < 3600:
                s0, e0 = i, j
                while s0 > 0 and soft[s0 - 1] and i - s0 < 12: s0 -= 1
                while e0 < len(soft) and soft[e0] and e0 - j < 12: e0 += 1
                if F[s0:e0, 0].max() < -30 and F[s0:e0, 2].max() < .55:
                    out.append((s0 / 100 + .01, (e0 + 3) / 100 - .02))
            i = j
        else: i += 1
    return out
BR = breath_regions()
words_t = [(w['s'], w['e']) for seg in json.load(open(os.path.join(B, 'transcript.json'))) for w in seg['words']]
gain_b = np.ones(len(a), dtype=np.float32); fd = int(.015 * SR)
for s0, e0 in BR:
    i0, i1 = int(s0 * SR), int(e0 * SR)
    if i1 - i0 < 2 * fd: continue
    gain_b[i0:i1] = np.minimum(gain_b[i0:i1], 0.02)
    gain_b[i0:i0 + fd] = np.minimum(gain_b[i0:i0 + fd], np.linspace(1, .02, fd))
    gain_b[i1 - fd:i1] = np.minimum(gain_b[i1 - fd:i1], np.linspace(.02, 1, fd))
a = a * gain_b
print('breaths muted:', [(round(s0, 2), round(e0 - s0, 2)) for s0, e0 in BR])

# 2) word-level leveller: smooth envelope -> gain toward target, capped, gated on noise
win = int(0.12 * SR); hop = int(0.01 * SR)
fr = np.array([np.sqrt(np.mean(a[i:i + win] ** 2) + 1e-12) for i in range(0, len(a), hop)])
db = 20 * np.log10(fr)
target, maxg = -20.0, 11.0
g = np.clip(target - db, -4, maxg)
g[db < -46] = 0.0                       # don't pump the noise floor
k = np.ones(9) / 9; g = np.convolve(g, k, mode='same')   # ~90 ms smoothing
gain = np.interp(np.arange(len(a)), np.arange(len(g)) * hop + win / 2, 10 ** (g / 20))
a = a * gain

# 3) shorten pauses: frames below -42 dB for > 0.22 s are cut down to 0.14 s
fr = np.array([np.sqrt(np.mean(a[i:i + int(0.02*SR)] ** 2) + 1e-12) for i in range(0, len(a), int(0.01*SR))])
quiet = 20 * np.log10(fr) < -42
runs, i = [], 0
while i < len(quiet):
    if quiet[i]:
        j = i
        while j < len(quiet) and quiet[j]: j += 1
        if (j - i) * 0.01 > 0.22: runs.append((i * 0.01, j * 0.01))
        i = j
    else: i += 1
keep, t, mapping = [], 0.0, []          # mapping: (orig_start, new_start, length)
cuts = []
for s, e in runs:
    if s <= 0.01: cs, ce = 0.0, max(0.0, e - 0.05)       # leading silence -> 0.05 s
    elif e >= len(a) / SR - 0.02: cs, ce = s + 0.25, e  # tail
    else: cs, ce = s + 0.07, e - 0.07
    if ce > cs: cuts.append((cs, ce))
segs, pos = [], 0.0
for cs, ce in cuts:
    segs.append((pos, cs)); pos = ce
segs.append((pos, len(a) / SR))
fade = int(0.008 * SR); parts = []; newt = 0.0
for s, e in segs:
    x = a[int(s * SR):int(e * SR)].copy()
    if len(x) > 2 * fade:
        x[:fade] *= np.linspace(0, 1, fade); x[-fade:] *= np.linspace(1, 0, fade)
    mapping.append((s, newt, e - s)); parts.append(x); newt += len(x) / SR
a = np.concatenate(parts)
print('pauses cut:', [(round(s, 2), round(e - s, 2)) for s, e in cuts])
print(f'duration {len(a)/SR:.2f}s')

def remap(t):
    for s, n, L in mapping:
        if t <= s + L: return n + max(0.0, t - s)
    return newt

# 4) gentle compression + loudness normalisation (-14 LUFS, -1.5 dBTP), prepend cover silence
pad = np.zeros(int(COVER * SR), dtype=np.float32)
raw = np.concatenate([pad, a.astype(np.float32), np.zeros(int(TAIL * SR), np.float32)]).tobytes()
# voice track (also mixed with music by jantung/mix.py)
ff(['-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af',
    'acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=3,loudnorm=I=-14:TP=-1.5:LRA=7',
    '-ar', str(SR), '-ac', '2', os.path.join(OUT, 'voice.wav')], raw)

words = []
for seg in json.load(open(os.path.join(B, 'transcript.json'))):
    for w in seg['words']:
        words.append({'w': w['w'].strip(), 's': round(remap(w['s']) + COVER, 3), 'e': round(remap(w['e']) + COVER, 3)})
json.dump({'cover': COVER, 'duration': round(COVER + newt + TAIL, 3), 'endcard': ENDCARD, 'words': words},
          open(os.path.join(OUT, 'words.json'), 'w'), ensure_ascii=False, indent=0)
