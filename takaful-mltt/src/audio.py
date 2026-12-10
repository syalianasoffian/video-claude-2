"""Voice enhancement + soft SFX/music bed -> build/mix.wav (48 kHz stereo).
Voice chain lifts quiet / trailing-off words (dynaudnorm + compression) and normalises to -14 LUFS."""
import os, subprocess, wave, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build"); SR = 48000
COVER, END_HOLD, ENDCARD = 1.0, 0.25, 1.0          # must match src/index.html
rng = np.random.default_rng(3)

def run(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)

def voice():
    out = os.path.join(B, "voice_enh.wav")
    run("-i", os.path.join(B, "original.m4a"), "-af",
        "highpass=f=85,lowpass=f=14000,afftdn=nf=-28:tn=1,"
        "equalizer=f=250:t=q:w=1.2:g=-2.5,equalizer=f=3200:t=q:w=1.5:g=3,equalizer=f=9000:t=q:w=2:g=1.5,"
        "dynaudnorm=f=120:g=9:p=0.9:m=14:r=0.5,"
        "acompressor=threshold=-22dB:ratio=3.5:attack=4:release=90:makeup=2,"
        "loudnorm=I=-14:TP=-1.5:LRA=6,alimiter=limit=0.89",
        "-ac", "1", "-ar", str(SR), out)
    w = wave.open(out); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    # remove dead air (cuts.json from make_timeline.py) with 10 ms crossfades
    import json; parts, last, f = [], 0, int(.01 * SR)
    for a, b in json.load(open(os.path.join(B, "cuts.json"))):
        parts.append(x[last:int(a * SR)].copy()); last = int(b * SR)
    parts.append(x[last:])
    y = parts[0]
    for q in parts[1:]:
        r = np.linspace(0, 1, f); y = np.concatenate([y[:-f], y[-f:] * (1 - r) + q[:f] * r, q[f:]])
    return y

def lp(x, c):
    k = 1 - np.exp(-2 * np.pi * np.broadcast_to(np.asarray(c, float), x.shape) / SR)
    y = np.empty_like(x); a = 0.0
    for i in range(len(x)): a += k[i] * (x[i] - a); y[i] = a
    return y

def whoosh(d=0.45):
    n = int(d * SR); t = np.linspace(0, 1, n); z = rng.standard_normal(n)
    c = 400 + 6000 * t ** 1.4
    return (lp(z, c) - lp(z, c * .3)) * np.sin(np.pi * t) ** 2 * .6

def pop(f=880, d=.12):
    t = np.arange(int(d * SR)) / SR
    return np.sin(2 * np.pi * np.cumsum(f * (1 + .5 * np.exp(-t * 60))) / SR) * np.exp(-t * 38) * .35

def ding(f=1318, d=.8):
    t = np.arange(int(d * SR)) / SR
    return sum(np.sin(2 * np.pi * f * m * t) * a for m, a in [(1, 1), (2.01, .3), (3.0, .1)]) * np.exp(-t * 6) * .18

def tick(d=.03):
    t = np.arange(int(d * SR)) / SR
    return np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 300) * .12

def thud(d=.4):
    t = np.arange(int(d * SR)) / SR
    return np.sin(2 * np.pi * np.cumsum(70 * (1 + np.exp(-t * 25))) / SR) * np.exp(-t * 9) * .5

def bed(n):
    """soft warm pad (Fmaj7 -> Dm7 -> Bbmaj7 -> C) with gentle pulse"""
    t = np.arange(n) / SR; y = np.zeros(n)
    chords = [[174.6, 220, 261.6, 329.6], [146.8, 174.6, 220, 261.6], [116.5, 146.8, 174.6, 220], [130.8, 164.8, 196, 246.9]]
    L = 4.0
    for k in range(int(n / SR / L) + 1):
        a, b = int(k * L * SR), min(n, int((k + 1) * L * SR + .5 * SR))
        if a >= n: break
        tt = t[a:b] - k * L; e = np.minimum(1, tt / .6) * np.minimum(1, np.maximum(0, (L + .5 - tt) / .8))
        for f in chords[k % 4]:
            y[a:b] += (np.sin(2 * np.pi * f * tt) + .3 * np.sin(2 * np.pi * 2 * f * tt + .3)) * e * .05
    y *= .75 + .25 * (0.5 + 0.5 * np.cos(2 * np.pi * t / 0.5)) ** 4   # 120 bpm pulse
    return y

v = voice()
END = COVER + len(v) / SR + END_HOLD
total = END + ENDCARD
n = int(total * SR); mix_v = np.zeros(n); fx = np.zeros(n)
o = int(COVER * SR); mix_v[o:o + len(v)] = v[:n - o]
def put(sig, at, g=1.0):
    i = int(at * SR); j = min(n, i + len(sig)); fx[i:j] += sig[:j - i] * g
V = lambda t: COVER + t                    # narration time -> video time
put(thud(), 0.02); put(whoosh(.5), 0.55)
for t in [3.0, 3.96, 4.82]: put(pop(), V(t))                       # deposit / legal fee / renovation chips
put(ding(), V(7.3), .7)
put(whoosh(), V(8.0)); put(pop(988), V(9.6))
put(thud(), V(13.9), .7)                                            # breadwinner fades
put(whoosh(), V(16.7))
for t in np.arange(V(17.45), V(18.3), .06): put(tick(), t)          # 35-year counter
put(thud(), V(20.6), .9)                                            # musibah at year 10
for t in np.arange(V(22.5), V(23.4), .06): put(tick(), t)
put(whoosh(), V(25.0)); put(thud(), V(29.7), .8); put(pop(700), V(31.4))
put(whoosh(), V(33.0)); put(ding(), V(36.3), .8)
for t in [39.6, 40.7, 42.2]: put(pop(1175), V(t))
for t in np.arange(V(42.4), V(43.8), .06): put(tick(), t)
put(ding(1568), V(43.9), .8)
put(whoosh(), V(44.8))
for t in np.arange(V(45.4), V(46.5), .06): put(tick(), t)
put(ding(1568, .6), V(46.5), .8)
for t in np.arange(V(47.36), V(48.2), .06): put(tick(), t)
put(ding(1760, .6), V(48.3), .8)
put(whoosh(), V(48.9)); put(whoosh(.5), END - .2); put(ding(1760), END + .1)
music = bed(n)
# duck music under voice
envv = np.convolve(np.abs(mix_v), np.ones(int(.2 * SR)) / int(.2 * SR), "same")
duck = 1 - .6 * np.clip(envv / .05, 0, 1)
music *= np.convolve(duck, np.ones(4800) / 4800, "same")
fade = np.ones(n); fade[:int(.3 * SR)] = np.linspace(0, 1, int(.3 * SR)); fade[-int(.4 * SR):] = np.linspace(1, 0, int(.4 * SR))
mono = mix_v + fx + music * fade
st = np.stack([mono + .02 * music, mono - .02 * music], 1)
st /= max(1, np.abs(st).max() / .97)
w = wave.open(os.path.join(B, "mix.wav"), "w"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((st * 32767).astype(np.int16).tobytes()); w.close()
open(os.path.join(B, "meta.js"), "w").write(f"window.END_START={END:.3f};window.TOTAL={total:.3f};")
print(f"total {total:.2f}s  voice {len(v)/SR:.2f}s")
