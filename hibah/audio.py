"""Hibah explainer soundtrack.
1. Cleans the original narration (denoise, EQ, smooth gain riding so quiet words don't sink).
2. Tightens long pauses ("yang terdiam") down to a short natural breath.
3. Remaps the word timestamps onto the new timeline -> build/hibah/timeline.json
4. Adds a 1 s cover intro hit, background song (piano/pad/bass/beat, ducked gently) and light SFX -> build/hibah/mix.wav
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
# Smooth "riding the fader": a 120 ms loudness envelope is measured every 10 ms and
# each speech frame is gained toward one target level (max +15 dB / -8 dB). The gain
# curve is smoothed forward+backward (zero phase) so there is no pumping, and
# silences are left alone so background noise is not lifted.
def ride(x):
    hop = int(0.01 * SR); nfr = len(x) // hop + 1
    pw = np.array([np.mean(x[i * hop:(i + 1) * hop] ** 2) if i * hop < len(x) else 0 for i in range(nfr)]) + 1e-12
    win = 12
    envdb = 10 * np.log10(np.convolve(pw, np.ones(win) / win, mode="same") + 1e-12)
    floor = np.percentile(envdb, 10)
    speech = envdb > -54
    print(f"ride: floor {floor:.1f} dB")
    target = np.percentile(envdb[speech], 70)
    g = np.where(speech, np.clip(target - envdb, -6, 16), 0.0)
    a = 1 - np.exp(-1 / 3)                       # ~30 ms smoothing at 10 ms frames
    for direction in (1, -1):
        idx = range(nfr) if direction == 1 else range(nfr - 1, -1, -1)
        acc = 0.0; out = np.empty(nfr)
        for i in idx: acc += a * (g[i] - acc); out[i] = acc
        g = out
    gain = np.interp(np.arange(len(x)), np.arange(nfr) * hop + hop / 2, 10 ** (g / 20))
    return x * gain


rode = os.path.join(B, "voice_rode.wav"); write(rode, ride(read(tight)))
clean = os.path.join(B, "voice_clean.wav")
ff(rode, clean, "acompressor=threshold=-20dB:ratio=2.5:attack=8:release=150:makeup=2,"
                "alimiter=limit=0.89,loudnorm=I=-14:TP=-1.5:LRA=5")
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

OUTRO = 1.0          # end card: follow / like / share + DM
t_outro = COVER + len(voice) / SR + 0.9
dur = t_outro + OUTRO
key = {name: W[find(name)]["s"] for name in ["tapi", "sebab", "untuk", "so"]}
tl = {"fps": 30, "duration": round(dur, 2), "cover": COVER, "outro": round(t_outro, 3), "cues": cues,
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


# ---- background song: warm piano + pad + bass + soft beat, 88 bpm ----------
# F - C - Dm - Bb (hopeful), arranged to follow the story:
#   intro/problem: piano + pad | risk ("Tapi"): stripped back | solution ("Sebab itu"): full beat
def hz(m): return 440 * 2 ** ((m - 69) / 12)
BPM = 88; beat = 60 / BPM; bar = 4 * beat
prog = [[53, 57, 60, 65], [48, 55, 60, 64], [50, 57, 62, 65], [46, 53, 58, 62]]   # MIDI voicings
t_risk = W[find("tapi")]["s"]; t_sol = W[find("sebab", find("tapi"))]["s"]; t_end = W[-1]["e"]


def note(f, d, kind):
    n = int(d * SR); tt = np.arange(n) / SR
    if kind == "piano":
        y = sum(np.sin(2 * np.pi * f * h * tt * (1 + 0.0004 * h)) * a * np.exp(-tt * (2.2 + h * 1.3))
                for h, a in [(1, 1), (2, .45), (3, .2), (4, .1), (5, .05)])
        y *= 1 - np.exp(-tt * 400)
    elif kind == "pad":
        y = sum(np.sin(2 * np.pi * f * h * tt + h) / h ** 1.6 for h in range(1, 6))
        y += sum(np.sin(2 * np.pi * f * 1.004 * h * tt) / h ** 1.6 for h in range(1, 4)) * .6
        y *= env(n, 0.6, 0.9)
    elif kind == "bass":
        y = (np.sin(2 * np.pi * f * tt) + .25 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 1.8) * (1 - np.exp(-tt * 300))
    return y


def lowpass(x, fc):
    k = 1 - np.exp(-2 * np.pi * fc / SR)
    from scipy.signal import lfilter
    return lfilter([k], [1, k - 1], x)


piano = np.zeros(N); pad = np.zeros(N); bass = np.zeros(N); drums = np.zeros(N)
nb = int(dur / bar) + 1
arp = [0, 2, 1, 3, 2, 1, 3, 2]                         # 8th-note arpeggio pattern
for b in range(nb):
    ch = prog[b % 4]; t0 = b * bar
    sp = int(t0 * SR)
    if sp >= N: break
    for i, ix in enumerate(arp):                        # piano arpeggio (8ths)
        at = t0 + i * beat / 2
        if at >= dur: break
        vel = .55 if i % 2 else .8
        if t_risk <= at < t_sol and i % 2: continue     # sparser during the risk part
        y = note(hz(ch[ix] + 12), 1.6, "piano") * vel
        s0 = int(at * SR); n = min(len(y), N - s0); piano[s0:s0 + n] += y[:n]
    for m in ch[:3]:                                     # pad chord
        y = note(hz(m), bar + .8, "pad"); n = min(len(y), N - sp); pad[sp:sp + n] += y[:n] * .35
    if not (t_risk <= t0 < t_sol):                      # bass on 1 and 3
        for k in (0, 2):
            at = t0 + k * beat; y = note(hz(ch[0] - 12), beat * 2, "bass")
            s0 = int(at * SR); n = min(len(y), max(0, N - s0)); bass[s0:s0 + n] += y[:n]
    if t0 >= t_sol - .01 and t0 < t_end:               # soft beat once the solution arrives
        for k in range(8):
            at = t0 + k * beat / 2; s0 = int(at * SR)
            if k in (0, 4, 5):
                n = int(.35 * SR); tt = np.arange(n) / SR
                y = np.sin(2 * np.pi * np.cumsum(45 + 90 * np.exp(-tt * 30)) / SR) * np.exp(-tt * 9)
                n = min(n, N - s0); drums[s0:s0 + n] += y[:n] * .9
            n = int(.06 * SR); y = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 70)
            y = y - lowpass(y, 6000)
            n = min(n, max(0, N - s0)); drums[s0:s0 + n] += y[:n] * (.18 if k % 2 else .1)
            if k in (2, 6):                              # soft clap
                n = int(.15 * SR); y = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 25)
                y = lowpass(y, 2500) - lowpass(y, 900); n = min(n, max(0, N - s0)); drums[s0:s0 + n] += y[:n] * .5


def norm(x): return x / (np.abs(x).max() + 1e-9)
# carve room for the voice: piano/pad kept below ~2.2 kHz
piano = lowpass(norm(piano), 2200); pad = lowpass(norm(pad), 1500)
music = norm(piano) * .55 + norm(pad) * .35 + norm(bass) * .45 + norm(drums) * .3
music[int(t_end * SR):] *= np.linspace(1, 0, N - int(t_end * SR)) ** .5   # outro tail
music = norm(music) * 0.35                                                  # bed ~14 dB under the voice

# gentle, slow sidechain: -5 dB under speech, 120 ms attack, 600 ms release (no pumping)
hop = int(0.01 * SR); nfr = N // hop + 1
vfr = np.array([np.sqrt(np.mean(vo[i * hop:(i + 1) * hop] ** 2)) if i * hop < N else 0 for i in range(nfr)])
tgt = np.where(20 * np.log10(vfr + 1e-9) > -40, 10 ** (-5 / 20), 1.0)
gg = np.empty(nfr); acc = 1.0
for i in range(nfr):
    c = 1 - np.exp(-1 / (12 if tgt[i] < acc else 60)); acc += c * (tgt[i] - acc); gg[i] = acc
music *= np.interp(np.arange(N), np.arange(nfr) * hop, gg)
def _db(x): return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
sl = slice(int(COVER * SR), int(t_end * SR))
print(f"voice {_db(vo[sl]):.1f} dB  music {_db(music[sl]):.1f} dB  (music sits {_db(vo[sl]) - _db(music[sl]):.1f} dB under the voice)")
music *= env(N, 0.05, 0.3)
music[:int(COVER * SR)] *= 0.6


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
put(whoosh(0.5), t_outro - 0.25, 0.5); put(ding(1047, 1.0), t_outro + 0.05, 0.45)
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
