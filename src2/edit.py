"""Find pauses in the talking-head audio and build an edit list that shortens them.
Usage: python3 src2/edit.py build2/voice16.wav build2/words.json build2/edl.json"""
import json, sys, wave
import numpy as np

wav, words_path, out = sys.argv[1:4]
wf = wave.open(wav)
sr = wf.getframerate()
a = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
dur = len(a) / sr
hop = int(sr * 0.01)
rms = np.array([np.sqrt(np.mean(a[i:i + 2 * hop] ** 2) + 1e-10) for i in range(0, len(a) - 2 * hop, hop)])
db = 20 * np.log10(rms)
db = np.convolve(db, np.ones(5) / 5, mode="same")
floor = np.percentile(db, 8)
speech = np.percentile(db, 70)
thr = -43.0  # pauses in this recording sit around -45..-60 dB, speech around -20..-30 dB
quiet = db < thr
print(f"floor {floor:.1f} speech {speech:.1f} thr {thr:.1f}")

KEEP_PAD = 0.11   # keep this much silence on each side of a cut (natural breath)
MIN_GAP = 0.37   # only trim clearly long pauses; fewer cuts = smoother
runs, i = [], 0
while i < len(quiet):
    if quiet[i]:
        j = i
        while j < len(quiet) and quiet[j]:
            j += 1
        s, e = i * 0.01, j * 0.01
        if e - s >= MIN_GAP:
            runs.append((s, e))
        i = j
    else:
        i += 1

START = max(0.0, runs[0][1] - 0.08) if runs and runs[0][0] < 0.1 else 0.0
END = dur
if runs and runs[-1][1] > dur - 0.1:
    END = runs[-1][0] + 0.12
    runs = runs[:-1]
if runs and runs[0][0] < 0.1:
    runs = runs[1:]

segs, cur = [], START
for s, e in runs:
    segs.append([round(cur, 3), round(s + KEEP_PAD, 3)])
    cur = e - KEEP_PAD
segs.append([round(cur, 3), round(END, 3)])
for s, e in runs:
    print(f"pause {s:.2f}-{e:.2f} ({e - s:.2f}s)")

def src_to_out(t):
    acc = 0.0
    for s, e in segs:
        if t < s:
            return acc
        if t <= e:
            return acc + t - s
        acc += e - s
    return acc

words = json.load(open(words_path))
fixed = []
for s, e, w in words:
    if w.startswith("-") and fixed:  # "tiba" "-tiba"
        fixed[-1][2] += w; fixed[-1][1] = e; continue
    fixed.append([s, e, w])
REPL = {"belakunya": "berlakunya"}
ow = []
for s, e, w in fixed:
    core = w.strip(".,?!")
    w = w.replace(core, REPL.get(core, core))
    ow.append([round(src_to_out(max(s, START)), 3), round(src_to_out(e), 3), w])
total = sum(e - s for s, e in segs)
json.dump({"segments": segs, "words": ow, "duration": round(total, 3)}, open(out, "w"), ensure_ascii=False, indent=1)
print("segments", len(segs), "edited duration", round(total, 2), "of", round(dur, 2))
