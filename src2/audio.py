"""Voice clean-up + pause cuts + soft synthesized background music with ducking.
Usage: python3 src2/audio.py build2/edl.json build2/mix.wav"""
import json, subprocess, sys, os
import numpy as np

SR = 48000
COVER, END = 1.0, 1.0
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "build2", "original.mov")
edl_path, out_path = sys.argv[1:3]
edl = json.load(open(edl_path))
tmp = os.path.join(ROOT, "build2")

def ff_read(args):
    raw = subprocess.run(["ffmpeg", "-v", "error", *args, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()

def ff_write(path, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                    "-c:a", "pcm_s16le", path], input=x.astype(np.float32).tobytes(), check=True)

# 1) cut pauses (10 ms equal-power crossfade at each join)
raw = ff_read(["-i", SRC])
xf = int(0.010 * SR)
voice = np.zeros(0, np.float32)
for s, e in edl["segments"]:
    seg = raw[int(s * SR):int(e * SR)].copy()
    if len(voice) >= xf:
        fade = np.sin(np.linspace(0, np.pi / 2, xf)) ** 2
        voice[-xf:] = voice[-xf:] * (1 - fade) + seg[:xf] * fade
        seg = seg[xf:]
    voice = np.concatenate([voice, seg])
cut_path = os.path.join(tmp, "voice_cut.wav")
ff_write(cut_path, voice)

# 2) clean-up: rumble cut, denoise, warmth/presence EQ, lift quiet words, compress, normalise
chain = ",".join([
    "highpass=f=85", "lowpass=f=13000",
    "afftdn=nr=12:nf=-50:tn=1",
    "equalizer=f=250:t=q:w=1.2:g=-2.5",
    "equalizer=f=3200:t=q:w=1.0:g=3",
    "equalizer=f=7000:t=q:w=1.5:g=-1.5",
    "dynaudnorm=f=150:g=9:p=0.9:m=10:r=0.6",
    "acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2",
    "loudnorm=I=-15:TP=-2:LRA=7",
])
voice = ff_read(["-i", cut_path, "-af", chain])
voice = voice[:int(edl["duration"] * SR)]

total = COVER + edl["duration"] + END
N = int(total * SR)
v = np.zeros(N, np.float32)
v[int(COVER * SR):int(COVER * SR) + len(voice)] = voice

# 3) background music: calm piano arpeggio + warm pad + soft pulse, 84 BPM
t = np.arange(N) / SR
BPM = 84; beat = 60 / BPM
def note(midi): return 440 * 2 ** ((midi - 69) / 12)
CH = [[53, 57, 60, 64], [55, 59, 62, 67], [52, 55, 59, 62], [57, 60, 64, 69]]   # Fmaj7 G Em7 Am
music = np.zeros(N, np.float32)
bar = 4 * beat
rng = np.random.default_rng(3)
for b in range(int(total / bar) + 2):
    chord = CH[b % 4]; t0 = b * bar
    i0 = int(t0 * SR); i1 = min(N, int((t0 + bar + 1.0) * SR))
    if i0 >= N: break
    tt = t[i0:i1] - t0
    env = np.minimum(1, tt / 0.9) * np.exp(-np.maximum(0, tt - bar) * 3)
    pad = sum(np.sin(2 * np.pi * note(m - 12) * tt * (1 + d)) for m in chord for d in (-0.0015, 0.0015))
    music[i0:i1] += 0.028 * env * pad
    # arpeggio in eighths
    for k in range(8):
        m = chord[[0, 1, 2, 3, 2, 1, 2, 3][k]] + 12
        s0 = t0 + k * beat / 2
        j0 = int(s0 * SR); j1 = min(N, j0 + int(1.6 * SR))
        if j0 >= N: break
        u = t[j0:j1] - s0
        f = note(m)
        tone = np.sin(2 * np.pi * f * u) + 0.35 * np.sin(4 * np.pi * f * u) * np.exp(-u * 6) + 0.12 * np.sin(6 * np.pi * f * u) * np.exp(-u * 9)
        music[j0:j1] += (0.05 if k % 2 == 0 else 0.035) * tone * np.exp(-u * 3.2) * np.minimum(1, u / 0.004)
    # soft low pulse on beats 1 and 3
    for k in (0, 2):
        s0 = t0 + k * beat; j0 = int(s0 * SR); j1 = min(N, j0 + int(0.5 * SR))
        if j0 >= N: break
        u = t[j0:j1] - s0
        music[j0:j1] += 0.09 * np.sin(2 * np.pi * (48 + 30 * np.exp(-u * 30)) * u) * np.exp(-u * 7)
# gentle low-pass for warmth (one-pole)
def lp(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); acc = 0.0
    from scipy.signal import lfilter
    return lfilter([1 - a], [1, -a], x).astype(np.float32)
try:
    music = lp(music, 5000)
except ImportError:
    pass
# fade in / out
music *= np.minimum(1, t / 0.4) * np.minimum(1, (total - t) / 0.6)

# 4) SFX: soft whooshes at the cover, the cut into the talk and the end card
def whoosh(at, dur=0.55, gain=0.12):
    n = int(dur * SR); u = np.arange(n) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    try:
        from scipy.signal import butter, sosfilt
        noise = sosfilt(butter(2, [400, 4000], "bandpass", fs=SR, output="sos"), noise).astype(np.float32)
    except ImportError:
        pass
    env = np.sin(np.pi * np.clip(u / dur, 0, 1)) ** 2
    i = int(at * SR); j = min(N, i + n)
    music[i:j] += gain * (noise * env)[:j - i]
whoosh(0.0, 0.5, 0.10); whoosh(COVER - 0.3, 0.5, 0.12); whoosh(COVER + edl["duration"] - 0.3, 0.6, 0.12)

# 5) duck music under the voice
win = int(0.05 * SR)
envv = np.sqrt(np.convolve(v ** 2, np.ones(win) / win, mode="same"))
active = (envv > 0.01).astype(np.float32)
sm = int(0.25 * SR)
active = np.convolve(active, np.ones(sm) / sm, mode="same")
music_rms = np.sqrt(np.mean(music[int(COVER * SR):int((COVER + 5) * SR)] ** 2)) + 1e-9
music *= (10 ** (-30 / 20)) / music_rms            # ~ -30 dBFS RMS bed
gain = 10 ** ((-7 * np.clip(active, 0, 1)) / 20)   # extra -7 dB while she talks
in_talk = (t >= COVER) & (t < COVER + edl["duration"])
boost = np.where(in_talk, 1.0, 10 ** (6 / 20))     # louder on cover/end card
mix = v + music * gain * boost
pre = os.path.join(tmp, "mix_pre.wav")
ff_write(pre, mix)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", pre, "-af", "loudnorm=I=-14:TP=-1.5:LRA=9", "-ar", str(SR),
                "-c:a", "pcm_s16le", out_path], check=True)
print("mix", out_path, round(total, 2), "s")
