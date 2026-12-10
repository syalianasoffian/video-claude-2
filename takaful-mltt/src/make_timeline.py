"""Whisper word timings + spelling fixes + pause trimming -> build/cuts.json, build/timeline.js"""
import json, os, subprocess, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = os.path.join(ROOT, "build")
# 1) pauses: shrink every silence longer than 0.3 s to ~0.24 s ("yang terdiam")
log = subprocess.run(["ffmpeg", "-hide_banner", "-i", os.path.join(B, "original.m4a"), "-af",
                      "silencedetect=n=-40dB:d=0.3", "-f", "null", "-"], capture_output=True, text=True).stderr
st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]; en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
cuts = [[round(s + .12, 3), round(e - .12, 3)] for s, e in zip(st, en) if s > 0.2 and e < 53.0]
json.dump(cuts, open(os.path.join(B, "cuts.json"), "w"))
def m(t): return t - sum(min(max(t - a, 0), b - a) for a, b in cuts)
# 2) words
FIX = {"lun": "loan", "Lun": "Loan", "istri": "isteri", "berbamping": "beban", "zaman.": "pinjaman.", "takah": "Takaful",
       "full": "", "dien": "DM", "350": "RM350", "90": "RM90", "sebulan": "sebulan.", "ke": "ke-", "korang": "korang", "Andai": "Andai"}
words = []
for s in json.load(open(os.path.join(B, "tr_small.json"))):
    for w in s["words"]:
        t = w["w"].strip(); t = FIX.get(t, t)
        if t == "" or t.startswith("-") or (words and words[-1][0].endswith("-")):
            words[-1][0] += t; words[-1][2] = w["e"]; continue
        if t == "ringgit": words[-1][2] = w["e"]; continue
        words.append([t, w["s"], w["e"]])
for w in words: w[1], w[2] = round(m(w[1]), 2), round(m(w[2]), 2)
chunks, cur = [], []
for w in words:
    cur.append(w)
    if w[0][-1] in ",.?" or len(cur) >= 4: chunks.append(cur); cur = []
if cur: chunks.append(cur)
mm = []
for c in chunks:
    if mm and len(c) == 1 and mm[-1][-1][0][-1] not in ",.?" and len(mm[-1]) < 5: mm[-1] += c
    else: mm.append(c)
data = [{"s": c[0][1], "e": c[-1][2], "w": c} for c in mm]
open(os.path.join(B, "timeline.js"), "w").write("window.SUBS=" + json.dumps(data, ensure_ascii=False) + ";")
print("cuts", len(cuts), "removed %.2fs" % sum(b - a for a, b in cuts))
for d in data: print(f"{d['s']:6.2f}-{d['e']:6.2f}  " + " ".join(f"{x[0]}@{x[1]}" for x in d["w"]))
