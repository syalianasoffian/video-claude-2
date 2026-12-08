"""Soundtrack: cleaned + levelled original voice (cut per the edit list), a soft
synthesized background bed ducked under the voice, and a few subtle transition SFX.
Output: build/reels/mix.wav (48 kHz stereo, -14 LUFS)."""
import json, os, subprocess, wave
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build", "reels")
SR = 48000
TL = json.load(open(os.path.join(B, "timeline.json")))
rng = np.random.default_rng(3)

def read(path):
    w = wave.open(path); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return x.reshape(-1, w.getnchannels()).mean(1)

# 1) voice clean-up: rumble/hiss removal, presence, compression + dynamic levelling so quiet words come up
vpath = os.path.join(B, "voice_clean.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(B, "original.mov"), "-af",
    "highpass=f=85,lowpass=f=13000,afftdn=nr=14:nf=-42:tn=1,"
    "equalizer=f=220:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.0:g=3,equalizer=f=9000:t=h:w=2000:g=1.5,"
    "dynaudnorm=f=120:g=9:p=0.9:m=8,"
    "acompressor=threshold=-22dB:ratio=3.5:attack=4:release=90:makeup=2,"
    "alimiter=limit=0.89",
    "-ac", "1", "-ar", str(SR), vpath], check=True)
src = read(vpath)

N = int(TL["duration"] * SR)
voice = np.zeros(N, np.float32)
pos = int(TL["cover"] * SR); fade = int(.012 * SR)
for a, b in TL["keep"]:
    seg = src[int(a * SR):int(b * SR)].copy()
    seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
    voice[pos:pos + len(seg)] += seg; pos += len(seg)

# 2) background music: gentle, warm "financial education" bed (Cmaj9 - Am9 - Fmaj7 - Gsus/add9), 84 bpm
t = np.arange(N) / SR
bpm = 84; beat = 60 / bpm; bar = beat * 4
def mtof(m): return 440 * 2 ** ((m - 69) / 12)
CH = [[48, 55, 59, 62, 64], [45, 52, 55, 59, 60], [41, 48, 52, 57, 60], [43, 50, 55, 57, 62]]
music = np.zeros((N, 2), np.float32)
for bi in range(int(N / SR / bar) + 2):
    ch = CH[bi % 4]; s0 = int(bi * bar * SR); n = int((bar + 1.2) * SR)
    if s0 >= N: break
    n = min(n, N - s0); tt = np.arange(n) / SR
    env = np.minimum(1, tt / .6) * np.exp(-np.maximum(0, tt - bar) * 4)
    pad = sum(np.sin(2 * np.pi * mtof(m) * tt * (1 + d)) for m in ch[1:] for d in (-.0015, .0015)) / 8
    pad += .5 * np.sin(2 * np.pi * mtof(ch[0] - 12) * tt)
    music[s0:s0 + n, 0] += .32 * pad * env; music[s0:s0 + n, 1] += .32 * pad * env
    # soft plucked arpeggio (8ths)
    arp = [ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[4] + 12, ch[3] + 12, ch[2] + 12, ch[4] + 12, ch[3] + 12]
    for k, m in enumerate(arp):
        p0 = s0 + int(k * beat / 2 * SR); pn = min(int(1.4 * SR), N - p0)
        if pn <= 0: continue
        pt = np.arange(pn) / SR; f = mtof(m)
        pl = (np.sin(2 * np.pi * f * pt) + .3 * np.sin(4 * np.pi * f * pt) * np.exp(-pt * 9)) * np.exp(-pt * 4.5) * (1 - np.exp(-pt * 400))
        pan = .5 + .3 * np.sin(k * 1.3)
        music[p0:p0 + pn, 0] += .11 * pl * (1 - pan); music[p0:p0 + pn, 1] += .11 * pl * pan
    # very soft kick on 1 & 3 + shaker on off-beats
    for k in range(4):
        p0 = s0 + int(k * beat * SR)
        if k % 2 == 0:
            kn = min(int(.3 * SR), N - p0)
            if kn > 0:
                kt = np.arange(kn) / SR
                kick = np.sin(2 * np.pi * (48 + 60 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 14)
                music[p0:p0 + kn] += (.16 * kick)[:, None]
        p1 = p0 + int(beat / 2 * SR); sn = min(int(.07 * SR), N - p1)
        if sn > 0:
            sh = rng.standard_normal(sn) * np.exp(-np.arange(sn) / SR * 60)
            sh = np.diff(sh, prepend=0)
            music[p1:p1 + sn] += (.02 * sh)[:, None]
# simple stereo "room": short tap delays
for d, g in ((.031, .25), (.047, .2), (.113, .12)):
    k = int(d * SR); music[k:, 0] += g * music[:-k, 1]; music[k:, 1] += g * music[:-k, 0]
# fades
fi = int(.25 * SR); fo = int(1.2 * SR)
music[:fi] *= np.linspace(0, 1, fi)[:, None]; music[-fo:] *= np.linspace(1, 0, fo)[:, None]

# ducking: music sits ~ -26 dB below voice peaks, dips further while she talks
venv = np.abs(voice)
w = int(.05 * SR); venv = np.convolve(venv, np.ones(w) / w, "same")
active = np.clip(venv / (venv.max() * .08), 0, 1)
sm = int(.25 * SR); active = np.convolve(active, np.ones(sm) / sm, "same")
duck = 1 - .55 * active

# 3) SFX: soft whooshes at scene changes, chime on cover + ending
def whoosh(d=.5):
    n = int(d * SR); x = rng.standard_normal(n); tt = np.linspace(0, 1, n)
    y = np.zeros(n); acc = 0; cut = 300 + 4500 * tt ** 1.5
    k = 1 - np.exp(-2 * np.pi * cut / SR)
    for i in range(n): acc += k[i] * (x[i] - acc); y[i] = acc
    return y * np.sin(np.pi * tt) ** 2
def chime(f=1046.5, d=1.2):
    n = int(d * SR); tt = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * h * tt) * np.exp(-tt * (3 + 2 * h)) / h for h in (1, 2.01, 3.02)) * (1 - np.exp(-tt * 300))
sfx = np.zeros(N, np.float32)
def put(x, at, g):
    p = int(at * SR); n = min(len(x), N - p); sfx[p:p + n] += g * x[:n]
T = TL["T"]
put(chime(1318.5), 0.02, .10); put(chime(1046.5), 0.10, .07)
for k in ("start", "mrtt", "merisau", "bijak", "coverage", "lumpsum", "ketiga", "sebab", "baru", "dm"):
    put(whoosh(.45), T[k] - .22, .05)
put(whoosh(.6), T["endMain"] - .3, .08); put(chime(1567.98), T["endMain"] + .05, .08)

mix = music * (duck * .55)[:, None] + voice[:, None] + sfx[:, None]
raw = os.path.join(B, "mix_raw.wav")
with wave.open(raw, "w") as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR)
    f.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.2:LRA=9", "-ar", str(SR),
                os.path.join(B, "mix.wav")], check=True)
print("wrote mix.wav")
