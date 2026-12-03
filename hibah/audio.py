"""Hibah explainer soundtrack.
1. Cleans the original narration (denoise, EQ, levelling so quiet words don't sink).
2. Tightens long pauses ("yang terdiam") down to a short natural breath.
3. Remaps the word timestamps onto the new timeline -> build/hibah/timeline.json
4. Adds a 1 s cover intro hit, soft pad bed and light SFX -> build/hibah/mix.wav
"""
import json, os, subprocess, wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build", "hibah")
SR = 48000
COVER = 1.0          # seconds of cover/hook before narration
rng = np.random.default_rng(3)
os.makedirs(B, exist_ok=True)


def read(path):
    w = wave.open(path)
    return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def write(path, x, ch=1):
    x = np.clip(x, -1, 1)
    w = wave.open(path, "wb"); w.setnchannels(ch); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()


def ff(src, dst, af):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", af, "-ac", "1", "-ar", str(SR), dst], check=True)


# ---------- 1. clean -------------------------------------------------------
pre = os.path.join(B, "voice_pre.wav")
ff(os.path.join(ROOT, "build", "hibah.m4a"), pre,
   "highpass=f=85,lowpass=f=13000,afftdn=nf=-32:nr=14,"
   "equalizer=f=250:t=q:w=1.2:g=-2,equalizer=f=3200:t=q:w=1.0:g=3.5,equalizer=f=7500:t=q:w=1.5:g=-2")
v = read(pre)

# ---------- 2. tighten pauses -------------------------------------------------
hop = int(0.02 * SR)
rms = np.array([np.sqrt(np.mean(v[i:i + hop] ** 2) + 1e-12) for i in range(0, len(v), hop)])
db = 20 * np.log10(rms)
quiet = db < -50
MAXGAP, KEEP = 0.30, 0.16
cuts = []                         # (start, end) seconds removed from the source
i = 0
while i < len(quiet):
    if quiet[i]:
        j = i
        while j < len(quiet) and quiet[j]: j += 1
        s, e = i * hop / SR, j * hop / SR
        lead = i == 0
        if lead:
            if e > 0.12: cuts.append((0.0, e - 0.08))
        elif e - s > MAXGAP and j < len(quiet):
            mid = (s + e) / 2
            cuts.append((mid - (e - s) / 2 + KEEP / 2, mid + (e - s) / 2 - KEEP / 2))
        i = j
    else:
        i += 1
cuts = [c for c in cuts if c[1] - c[0] > 0.05]

xf = int(0.012 * SR)
segs, pos = [], 0.0
for s, e in cuts + [(len(v) / SR, len(v) / SR)]:
    segs.append((pos, s)); pos = e
out = np.zeros(0, np.float32)
for s, e in segs:
    chunk = v[int(s * SR):int(e * SR)].copy()
    if len(chunk) < 2 * xf: continue
    chunk[:xf] *= np.linspace(0, 1, xf); chunk[-xf:] *= np.linspace(1, 0, xf)
    out = np.concatenate([out, chunk])
removed = sum(e - s for s, e in cuts)
print(f"pauses tightened: {len(cuts)}  removed {removed:.2f}s  -> {len(out) / SR:.2f}s")


def remap(t):
    sh = 0.0
    for s, e in cuts:
        if t >= e: sh += e - s
        elif t > s: sh += t - s
    return t - sh + COVER


tight = os.path.join(B, "voice_tight.wav"); write(tight, out)

# ---------- levelling: lift sunken words, even out, broadcast loudness -------
clean = os.path.join(B, "voice_clean.wav")
ff(tight, clean, "dynaudnorm=f=120:g=9:p=0.9:m=12,"
                 "acompressor=threshold=-22dB:ratio=3.5:attack=4:release=90:makeup=3,"
                 "alimiter=limit=0.89,loudnorm=I=-14:TP=-1.5:LRA=6")
voice = read(clean)

# ---------- 3. subtitles (corrected transcript, remapped timing) ------------
raw = [w for s in json.load(open(os.path.join(ROOT, "build", "words.json"))) for w in s["words"]]
W = [dict(w=w["w"].strip(), s=w["s"], e=w["e"]) for w in raw]


def find(word, start=0):
    for k in range(start, len(W)):
        if W[k]["w"].lower().strip("?,.") == word.lower(): return k
    raise KeyError(word)

# whisper mis-hearings -> what is actually said
W[0] = dict(w="Korang", s=W[0]["s"] + 0.45, e=W[1]["e"]); del W[1]
fix = {"komumen": "komitmen", "ini.": "ni.", "hidupan?": "kehidupan?", "tahul": "tahu"}
for w in W:
    if w["w"] in fix: w["w"] = fix[w["w"]]
    if w["w"].startswith("komumen"): w["w"] = "komitmen"
k = find("lagi"); W[k]["w"] = "Lagi-lagi"; W[k]["e"] = W[k + 1]["e"]; del W[k + 1]
k = find("nak", find("orang", 5)); W[k]["w"] = "anak."
k = find("anak", k + 1); W[k]["w"] = "anak-anak."; W[k]["e"] = W[k + 1]["e"]; del W[k + 1]
k = find("350"); W[k]["w"] = "RM350"; W[k + 2]["w"] = "ribu,"; W[k + 1]["w"], W[k + 2]["w"] = "ribu,", ""; W[k + 1]["e"] = W[k + 2]["e"]; del W[k + 2]
k = find("3", find("komitmen", 20)); W[k]["w"] = "RM3"; W[k + 1]["e"] = W[k + 2]["e"]; del W[k + 2]
for w in W:
    w["s"], w["e"] = round(remap(w["s"]), 3), round(remap(w["e"]), 3)

# subtitle cues: break on punctuation / max 5 words
cues, cur = [], []
for w in W:
    cur.append(w)
    if w["w"][-1] in ".?" or (w["w"][-1] == "," and len(cur) >= 2) or len(cur) >= 5:
        cues.append(cur); cur = []
if cur: cues.append(cur)
for a, b in zip(W, W[1:]):
    if a["w"][-1] in ".?": b["w"] = b["w"][0].upper() + b["w"][1:]
cues = [{"s": c[0]["s"], "e": c[-1]["e"], "words": c} for c in cues]

dur = COVER + len(voice) / SR + 0.9
key = {name: W[find(name)]["s"] for name in ["tapi", "sebab", "untuk", "so"]}
tl = {"fps": 30, "duration": round(dur, 2), "cover": COVER, "cues": cues,
      "t": {w["w"].lower().strip("?,.") + f"@{i}": w["s"] for i, w in enumerate(W)}}
json.dump(tl, open(os.path.join(B, "timeline.json"), "w"), ensure_ascii=False, indent=1)
print("duration", dur)
for c in cues: print(f'{c["s"]:6.2f} {" ".join(w["w"] for w in c["words"])}')

# ---------- 4. music bed + SFX ------------------------------------------------
N = int(dur * SR); t = np.arange(N) / SR
mix = np.zeros((N, 2), np.float32)
vo = np.zeros(N); vo[int(COVER * SR):int(COVER * SR) + len(voice)] = voice


def env(n, a, r):
    e = np.ones(n); a, r = int(a * SR), int(r * SR)
    if a: e[:a] = np.linspace(0, 1, a)
    if r: e[-r:] *= np.linspace(1, 0, r)
    return e


# soft pad: Dm - Bb - F - C  (2 bars each ~4s), warm sines, slow attack
chords = [[146.8, 174.6, 220.0], [116.5, 146.8, 174.6], [130.8, 174.6, 220.0], [130.8, 164.8, 196.0]]
pad = np.zeros(N); L = 4.0
for ci in range(int(dur / L) + 1):
    s = int(ci * L * SR); n = min(int((L + 1.5) * SR), N - s)
    if n <= 0: break
    tt = np.arange(n) / SR
    tone = sum(np.sin(2 * np.pi * f * tt + p) + 0.3 * np.sin(2 * np.pi * 2 * f * tt)
               for f, p in zip(chords[ci % 4], (0, 1, 2)))
    pad[s:s + n] += tone * env(n, 1.2, 1.5)
pad /= np.abs(pad).max()
# gentle pulse (plucked) on the beat at 100 bpm, quiet
pl = np.zeros(N); beat = 60 / 100
notes = [293.7, 349.2, 440.0, 349.2]
for bi in range(int(dur / beat)):
    s = int(bi * beat * SR); n = min(int(0.5 * SR), N - s); tt = np.arange(n) / SR
    pl[s:s + n] += np.sin(2 * np.pi * notes[bi % 4] * 2 * tt) * np.exp(-tt * 9) * (0.6 if bi % 2 else 1)
pl /= np.abs(pl).max()
music = pad * 0.09 + pl * 0.035
# duck under the voice
venv = np.convolve(np.abs(vo), np.ones(int(0.25 * SR)) / int(0.25 * SR), mode="same")
duck = 1 - 0.45 * np.clip(venv / 0.05, 0, 1)
music *= duck
music *= env(N, 0.05, 1.5)
music[:int(COVER * SR)] *= 0.4


def put(x, at, g=1.0, pan=0.0):
    s = int(at * SR); n = min(len(x), N - s)
    if n <= 0 or s < 0: return
    mix[s:s + n, 0] += x[:n] * g * (1 - pan); mix[s:s + n, 1] += x[:n] * g * (1 + pan)


def whoosh(d=0.5):
    n = int(d * SR); tt = np.linspace(0, 1, n)
    x = rng.standard_normal(n)
    y = np.convolve(x, np.ones(6) / 6, mode="same") - np.convolve(x, np.ones(60) / 60, mode="same")
    return y * np.sin(np.pi * tt) ** 2 * 0.5


def pop(f=900, d=0.12):
    n = int(d * SR); tt = np.arange(n) / SR
    fr = f * (1 + 0.6 * np.exp(-tt * 60))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-tt * 35) * 0.4


def ding(f=1320, d=0.9):
    n = int(d * SR); tt = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * m * tt) * a for m, a in [(1, 1), (2.01, .35), (3.02, .12)]) * np.exp(-tt * 5) * 0.25


def boom(d=0.9):
    n = int(d * SR); tt = np.arange(n) / SR
    fr = 55 + 70 * np.exp(-tt * 18)
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-tt * 4.5) * 0.9


def tick(d=0.03):
    n = int(d * SR); return rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 200) * 0.12


put(boom(), 0.02, 0.8); put(ding(880), 0.05, 0.6)
put(whoosh(0.55), COVER - 0.3, 0.6)
sfx = json.load(open(os.path.join(ROOT, "hibah", "sfx.json"))) if os.path.exists(os.path.join(ROOT, "hibah", "sfx.json")) else []
for ev in sfx:
    kind, at = ev["k"], ev["t"]
    if kind == "pop": put(pop(ev.get("f", 900)), at, 0.5, ev.get("pan", 0))
    elif kind == "whoosh": put(whoosh(), at - 0.25, 0.45)
    elif kind == "ding": put(ding(ev.get("f", 1320)), at, 0.5)
    elif kind == "boom": put(boom(), at, 0.5)
    elif kind == "ticks":
        for k in range(int(ev["d"] / 0.05)): put(tick(), at + k * 0.05, 0.6)

mix[:, 0] += music + vo; mix[:, 1] += music + vo
mix *= 0.98 / max(1.0, np.abs(mix).max() / 0.98)
write(os.path.join(B, "mix_pre.wav"), mix.reshape(-1), ch=2)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(B, "mix_pre.wav"),
                "-af", "alimiter=limit=0.9,loudnorm=I=-14:TP=-1.0:LRA=7", "-ar", str(SR),
                os.path.join(B, "mix.wav")], check=True)
print("wrote mix.wav")
