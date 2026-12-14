"""Voice enhancement + pause tightening + soft music bed / SFX.
in : build/original.m4a, src/transcript.json
out: build/mix.wav, build/timeline.json  (word + scene times on the final video clock)"""
import json, os, subprocess, wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build"); S = os.path.join(ROOT, "src")
SR = 48000
COVER = 1.2          # cover/hook before the narration starts
OUTRO = 1.2          # ending card (~1 s fully visible)
MAX_GAP = 0.28       # longest pause kept inside the narration
rng = np.random.default_rng(3)


def wav_read(p):
    w = wave.open(p); return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def wav_write(p, x, ch=1):
    x = np.clip(x, -1, 1); w = wave.open(p, "wb"); w.setnchannels(ch); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()


# 1) enhance: clean rumble/noise, lift quiet (“tenggelam”) syllables, add presence, normalise
enh = os.path.join(B, "voice_enh.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(B, "original.m4a"), "-af",
                "highpass=f=75,afftdn=nf=-32:tn=1,"
                "equalizer=f=250:t=q:w=1.2:g=-2.5,equalizer=f=3200:t=q:w=1.0:g=3.5,equalizer=f=9000:t=q:w=1:g=1.5,"
                "speechnorm=e=8:r=0.0002:l=1:p=0.9,"
                "acompressor=threshold=-22dB:ratio=3:attack=4:release=120:makeup=2,"
                "deesser=i=0.35,loudnorm=I=-15:TP=-1.5:LRA=6",
                "-ac", "1", "-ar", str(SR), enh], check=True)
v = wav_read(enh)

# 2) find pauses (“terdiam”) by short-term energy and shorten them
hop = int(0.01 * SR)
e = np.array([np.sqrt(np.mean(v[i:i + hop] ** 2) + 1e-12) for i in range(0, len(v) - hop, hop)])
db = 20 * np.log10(e)
floor = np.percentile(db, 8); thr = floor + 9
quiet = db < thr
segs = []  # kept source ranges [a,b) in seconds
i = 0; n = len(quiet); cur = 0.0
runs = []
while i < n:
    if quiet[i]:
        j = i
        while j < n and quiet[j]: j += 1
        runs.append((i * 0.01, j * 0.01)); i = j
    else: i += 1
cuts = []
for a, b in runs:
    if a == 0: cuts.append((0, max(0, b - 0.08))); continue          # leading silence
    if b >= (n - 1) * 0.01: cuts.append((a + 0.15, len(v) / SR)); continue
    if b - a > MAX_GAP:
        keep = MAX_GAP / 2; cuts.append((a + keep, b - keep))
pos = 0.0
for a, b in cuts:
    if a > pos: segs.append((pos, a))
    pos = max(pos, b)
if pos < len(v) / SR: segs.append((pos, len(v) / SR))

fade = int(0.012 * SR)
parts = []
for a, b in segs:
    x = v[int(a * SR):int(b * SR)].copy()
    if len(x) > 2 * fade:
        x[:fade] *= np.linspace(0, 1, fade); x[-fade:] *= np.linspace(1, 0, fade)
    parts.append(x)
voice = np.concatenate(parts)


def remap(t):
    """source time -> narration time (before cover offset)"""
    acc = 0.0
    for a, b in segs:
        if t < a: return acc
        if t <= b: return acc + (t - a)
        acc += b - a
    return acc


NAR = len(voice) / SR
TOTAL = COVER + NAR + OUTRO
print(f"narration {len(v)/SR:.2f}s -> {NAR:.2f}s   total {TOTAL:.2f}s   cuts {len(cuts)}")

# 3) words (cleaned spelling for subtitles) on the final clock
FIX = {"istri": "isteri", "istri.": "isteri.", "Istri": "Isteri", "istrinya": "isterinya", "porsiun": "porsion",
       "perlapan": "per lapan", "libeliti,": "liabiliti,", "waksiat?": "wasiat?", "seramai": "ramai", "Okay,": "Okey,"}
tr = json.load(open(os.path.join(S, "transcript.json")))
words = []
for s in tr:
    for w in s["words"]:
        t = w["w"].strip()
        if t.startswith("-") and words: words[-1]["w"] += t; continue
        if t.startswith(",") and words: words[-1]["w"] += t; words[-1]["e"] = COVER + remap(w["e"]); continue
        words.append({"w": FIX.get(t, t), "s": COVER + remap(w["s"]), "e": COVER + remap(w["e"])})
src_words = [w["w"].strip() for s in tr for w in s["words"]]
T = lambda idx: COVER + remap([w for s in tr for w in s["words"]][idx]["s"])   # scene cue at source word idx
cues = {k: round(T(i), 3) for k, i in {
    "q1": 0, "hand": 10, "f1": 15, "f2": 17, "f3": 20, "f4": 24, "f5": 30, "share": 34, "eighth": 38,
    "who": 44, "isteri": 56, "list": 61, "l2": 67, "l3": 83, "l4": 95, "l5": 101, "l6": 110,
    "burden": 117, "hibah": 124, "because": 134, "heavy": 140, "price": 150, "rm90": 153, "dm": 155}.items()}
cues["outro"] = round(COVER + NAR, 3)
json.dump({"fps": 30, "duration": round(TOTAL, 3), "cover": COVER, "words": words, "cues": cues},
          open(os.path.join(B, "timeline.json"), "w"), ensure_ascii=False, indent=1)

# 4) soundtrack: voice + quiet pad bed (ducked) + light whooshes/pops on cues
N = int(TOTAL * SR); L = np.zeros(N); R = np.zeros(N)
o = int(COVER * SR); L[o:o + len(voice)] += voice; R[o:o + len(voice)] += voice


def lp(x, c):
    k = 1 - np.exp(-2 * np.pi * c / SR); y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc += k * (x[i] - acc); y[i] = acc
    return y


t = np.arange(N) / SR
chords = [[220, 277.2, 329.6], [196, 246.9, 293.7], [174.6, 220, 261.6], [196, 246.9, 329.6]]  # A, G, F, G-ish
pad = np.zeros(N); bar = 4.0
for k, ch in enumerate(chords * int(TOTAL // (bar * 4) + 1)):
    a = int(k * bar * SR); b = min(N, int((k + 1) * bar * SR) + int(0.5 * SR))
    if a >= N: break
    tt = np.arange(b - a) / SR; env = np.minimum(1, tt / 0.8) * np.minimum(1, (b - a) / SR - tt) .clip(0, 1)
    for f in ch:
        for det in (-0.6, 0.6):
            pad[a:b] += np.sin(2 * np.pi * (f + det) * tt) * env * 0.05
pad += np.sin(2 * np.pi * 55 * t) * 0.02
duck = np.ones(N); env_v = np.abs(L)
win = int(0.25 * SR); sm = np.convolve(env_v, np.ones(win) / win, "same")
duck = 1 - 0.45 * np.clip(sm / 0.05, 0, 1)
pad *= duck * 0.55
L += pad; R += pad


def whoosh(d=0.5):
    n = int(d * SR); tt = np.linspace(0, 1, n); x = rng.standard_normal(n)
    y = lp(x, 3000) - lp(x, 500); return y * np.sin(np.pi * tt) ** 2 * 0.12


def pop(f=880, d=0.12):
    n = int(d * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * f * tt * (1 + 0.3 * np.exp(-tt * 50))) * np.exp(-tt * 40) * 0.12


def add(x, at, pan=0):
    a = int(at * SR); b = min(N, a + len(x)); L[a:b] += x[:b - a] * (1 - pan); R[a:b] += x[:b - a] * (1 + pan)


wh = whoosh()
for k in ["hand", "share", "who", "list", "burden", "hibah", "price", "outro"]:
    add(wh, cues[k] - 0.25)
add(wh, 0.0)
for k in ["f1", "f2", "f3", "f4", "f5", "l2", "l3", "l4", "l5", "l6", "rm90"]:
    add(pop(1046 if k.startswith("f") else 784), cues[k])
st = np.stack([L, R], 1).ravel()
st /= max(1.0, np.abs(st).max() / 0.97)
wav_write(os.path.join(B, "mix.wav"), st, 2)
wav_write(os.path.join(B, "voice_only.wav"), voice)
print(json.dumps(cues))
