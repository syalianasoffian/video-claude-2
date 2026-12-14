"""Build the edit decision list for the Meta Ads talking-head edit.

Reads  build/ad/original.mov, meta_ad/transcript_raw.json, build/ad/faces.json
Writes build/ad/timeline.json  (segments, zoom curve inputs, subtitle cues, graphics events)

All times inside the graphics/zoom tables below are SOURCE times (seconds in the
original recording); they are mapped to output time after the pauses are cut.
"""
import json, re, subprocess, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build", "ad")
SRC = os.path.join(B, "original.mov")

COVER = 1.2          # seconds of hook cover before the video starts
END_HOLD = 3.4       # seconds the CTA end card holds after the last frame
SPEECH_END = 83.45   # keep her natural smile after the last word
HOLD_FRAME = 83.10   # smiling frame used for cover + end card

# ---------------------------------------------------------------- pauses
def silences(th=-30, d=0.30):
    out = subprocess.run(["ffmpeg", "-i", SRC, "-vn", "-af",
                          f"highpass=f=100,silencedetect=n={th}dB:d={d}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    t = [float(x) for x in re.findall(r"silence_(?:start|end): ([0-9.]+)", out)]
    return list(zip(t[0::2], t[1::2]))

PAD_BEFORE, PAD_AFTER = 0.09, 0.11   # breathing room kept around each word
segs, cur = [], 0.0
for s, e in silences():
    if e > SPEECH_END - 0.5:
        break
    a, b = s + PAD_AFTER, e - PAD_BEFORE
    if b - a >= 0.12:                 # only cut when it actually removes something
        segs.append([cur, a]); cur = b
segs.append([cur, SPEECH_END])

# output timeline: cover | segments | end hold
o = COVER
seg_out = []
for a, b in segs:
    seg_out.append({"src_in": round(a, 3), "src_out": round(b, 3), "out_in": round(o, 3)})
    o += b - a
BODY_END = o
TOTAL = BODY_END + END_HOLD

def m(t):
    """source time -> output time (clamped into kept material)"""
    for s in seg_out:
        if t < s["src_in"]:
            return s["out_in"]
        if t <= s["src_out"]:
            return s["out_in"] + t - s["src_in"]
    return BODY_END

# ---------------------------------------------------------------- words
raw = json.load(open(os.path.join(ROOT, "meta_ad", "transcript_raw.json")))
words = []
for seg in raw:
    for w in seg["words"]:
        txt = w["w"].strip()
        if txt.startswith("-") and words:          # rawatan -rawatan -> rawatan-rawatan
            words[-1]["t"] += txt; words[-1]["e"] = w["e"]; continue
        if txt.startswith(",") and words:          # RM2 ,500 -> RM2,500
            words[-1]["t"] += txt; words[-1]["e"] = w["e"]; continue
        words.append({"t": txt, "s": w["s"], "e": w["e"]})
FIX = {"critical": "kritikal", "Terbaik,": "terbaik,", "yang...": "yang", "So,": "So,"}
for w in words:
    w["t"] = FIX.get(w["t"], w["t"])

# keyword highlight (y = yellow, b = light blue)
PHRASES = [
    ("jangan sign dulu", "y"), ("tiga perkara", "y"), ("pertama", "y"), ("kedua", "y"), ("ketiga", "y"),
    ("advanced treatment", "y"), ("targeted therapy", "y"), ("immunotherapy", "y"), ("hormon therapy", "y"),
    ("sangat tinggi", "y"), ("klinik", "y"), ("bonus", "y"), ("rm2,500", "y"), ("rm1,000", "y"),
    ("terbaik", "y"), ("bajet", "y"), ("keperluan", "y"),
    ("medical card", "b"), ("tiada claim", "b"), ("ada claim", "b"), ("dengue", "b"), ("influenza", "b"),
    ("pneumonia", "b"), ("bronchitis", "b"), ("rawatan advanced", "b"), ("sakit kritikal", "b"),
]
norm = lambda s: re.sub(r"[^\w,]", "", s.lower()).strip(",")
toks = [norm(w["t"]) for w in words]
for w in words:
    w["k"] = ""; w["ph"] = None; w["ph0"] = False
pid = 0
for ph, col in sorted(PHRASES, key=lambda p: -len(p[0].split())):
    p = ph.split()
    for i in range(len(toks) - len(p) + 1):
        if toks[i:i + len(p)] == p and not any(words[j]["k"] for j in range(i, i + len(p))):
            pid += 1
            for j in range(i, i + len(p)):
                words[j]["k"] = col; words[j]["ph"] = pid
            words[i]["ph0"] = len(p) > 1

# subtitle cues: short, one-line chunks broken on punctuation
cues, cur = [], []
def flush():
    if cur:
        cues.append(list(cur)); cur.clear()
for w in words:
    inside = cur and w["ph"] is not None and cur[-1]["ph"] == w["ph"]
    n = len(" ".join(x["t"] for x in cur + [w]))
    if cur and not inside and (n > 24 or len(cur) >= 4 or (w["ph0"] and len(cur) >= 2 and n > 16)):
        flush()
    cur.append(w)
    if w["t"][-1] in ",.?!":
        flush()
flush()
# fold one-word leftovers into a neighbour so no cue flashes by
i = 0
while i < len(cues):
    c = cues[i]
    L = lambda cs: len(" ".join(x["t"] for x in cs))
    if len(c) == 1 and len(cues) > 1:
        fwd = i + 1 < len(cues) and (i == 0 or cues[i - 1][-1]["t"][-1] in ".?") and L(c + cues[i + 1]) <= 30
        if fwd:
            cues[i + 1] = c + cues[i + 1]; del cues[i]; continue
        if i > 0 and L(cues[i - 1] + c) <= 32:
            cues[i - 1] += c; del cues[i]; continue
    i += 1
sub = []
for i, c in enumerate(cues):
    s = m(c[0]["s"]) - 0.04
    e = m(c[-1]["e"]) + 0.12
    if i + 1 < len(cues):
        nxt = m(cues[i + 1][0]["s"]) - 0.04
        e = nxt if nxt - e < 0.5 else e
    sub.append({"s": round(s, 3), "e": round(e, 3),
                "w": [{"t": x["t"].rstrip(",.") if x is c[-1] and x["t"][-1] in ",." else x["t"],
                       "k": x["k"], "s": round(m(x["s"]), 3)} for x in c]})

# ---------------------------------------------------------------- zoom (punch-ins), source times
PUNCH = [  # (start, end, zoom)
    (2.60, 6.45, 1.14),    # jangan sign dulu ... tiga perkara
    (6.60, 7.60, 1.08),    # yang pertama
    (28.70, 30.50, 1.15),  # sangat tinggi kosnya
    (33.78, 34.80, 1.08),  # yang kedua
    (45.10, 46.80, 1.08),  # yang ketiga
    (49.40, 50.30, 1.10),  # bonus
    (58.10, 60.70, 1.14),  # RM2,500
    (65.40, 67.30, 1.14),  # RM1,000
    (75.10, 76.00, 1.10),  # terbaik
]
punch = [{"s": round(m(a), 3), "e": round(m(b), 3), "z": z} for a, b, z in PUNCH]

# ---------------------------------------------------------------- graphics events, source times
G = [
    ("badge", 2.64, 5.30, {"text": "JANGAN SIGN DULU!", "icon": "alert"}),
    ("three", 5.38, 6.55, {"text": "3 PERKARA WAJIB ADA"}),
    ("step", 6.60, 33.70, {"n": 1, "label": "Advanced Treatment"}),
    ("title", 7.70, 11.20, {"n": 1, "text": "Cover <y>Advanced Treatment</y>?", "icon": "card"}),
    ("chips", 14.22, 16.80, {"style": "muted", "items": [["Rawatan biasa", 14.22], ["Pembedahan biasa", 15.84]]}),
    ("chips", 21.60, 25.45, {"style": "hl", "items": [["Targeted Therapy", 21.66], ["Immunotherapy", 23.32], ["Hormon Therapy", 24.52]]}),
    ("cost", 27.30, 33.70, {"text": "Kos rawatan sakit kritikal", "big": "SANGAT TINGGI", "icon": "bill"}),
    ("step", 33.78, 45.05, {"n": 2, "label": "Rawatan Klinik"}),
    ("title", 34.86, 38.80, {"n": 2, "text": "Boleh guna di <y>Klinik</y>?", "icon": "clinic"}),
    ("chips", 41.20, 45.05, {"style": "grid", "items": [["Dengue", 41.24], ["Influenza", 42.64], ["Pneumonia", 43.52], ["Bronchitis", 44.46]]}),
    ("step", 45.10, 69.85, {"n": 3, "label": "Bonus"}),
    ("title", 46.76, 50.90, {"n": 3, "text": "Ada <y>Bonus</y>?", "icon": "gift"}),
    ("chips", 51.08, 54.35, {"style": "check", "items": [["Tiada claim", 51.08], ["Ada claim", 52.40]]}),
    ("money", 55.86, 69.85, {"cards": [
        {"label": "Tiada claim", "pre": "Reward sehingga", "amt": 2500, "t": 58.12},
        {"label": "Ada claim", "pre": "Reward sehingga", "amt": 1000, "t": 65.46}]}),
    ("pop", 71.22, 75.05, {"text": "Masih survey pelan medical card?", "icon": "search"}),
    ("helper", 76.40, 82.60, {"text": "Yana bantu guide ikut <y>bajet</y> & <y>keperluan</y>", "icon": "chat"}),
]
gfx = []
for kind, a, b, p in G:
    p = dict(p)
    for it in p.get("items", []):
        it[1] = round(m(it[1]), 3)
    for c in p.get("cards", []):
        c["t"] = round(m(c["t"]), 3)
    gfx.append({"type": kind, "s": round(m(a), 3), "e": round(m(b), 3), **p})

json.dump({
    "fps": 30, "w": 1080, "h": 1350, "cover": COVER, "body_end": round(BODY_END, 3),
    "total": round(TOTAL, 3), "endcard": round(m(82.60), 3), "hold_frame": HOLD_FRAME, "speech_end": SPEECH_END,
    "segments": seg_out, "punch": punch, "subs": sub, "gfx": gfx,
}, open(os.path.join(B, "timeline.json"), "w"), ensure_ascii=False, indent=1)
cut = sum(b - a for a, b in segs)
print(f"{len(segs)} segments, kept {cut:.2f}s of {SPEECH_END:.2f}s (removed {SPEECH_END - cut:.2f}s); "
      f"total {TOTAL:.2f}s; {len(sub)} subtitle cues")
