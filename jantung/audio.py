"""Clean the narration: denoise, lift quiet words, shorten pauses, loudness-normalise.
Writes build/jantung/voice.wav and build/jantung/words.json (word times in the cleaned audio,
shifted by COVER seconds so they line up with the final video)."""
import json, subprocess, numpy as np, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, 'build'); OUT = os.path.join(B, 'jantung'); os.makedirs(OUT, exist_ok=True)
SR = 48000; COVER = 1.0

def ff(args, data=None):
    return subprocess.run(['ffmpeg', '-v', 'error', '-y'] + args, input=data, capture_output=True, check=True).stdout

# 1) denoise + EQ, decode to float
pre = ff(['-i', os.path.join(B, 'jantung.m4a'), '-af',
          'highpass=f=85,afftdn=nr=14:nf=-48:tn=1,equalizer=f=200:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1.2:g=3',
          '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'])
a = np.frombuffer(pre, dtype=np.float32).copy()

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
raw = np.concatenate([pad, a.astype(np.float32), np.zeros(int(1.2 * SR), np.float32)]).tobytes()
ff(['-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af',
    'acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=3,loudnorm=I=-14:TP=-1.5:LRA=7',
    '-ar', str(SR), '-ac', '2', os.path.join(OUT, 'voice.wav')], raw)

words = []
for seg in json.load(open(os.path.join(B, 'transcript.json'))):
    for w in seg['words']:
        words.append({'w': w['w'].strip(), 's': round(remap(w['s']) + COVER, 3), 'e': round(remap(w['e']) + COVER, 3)})
json.dump({'cover': COVER, 'duration': round(COVER + newt + 1.2, 3), 'words': words},
          open(os.path.join(OUT, 'words.json'), 'w'), ensure_ascii=False, indent=0)
