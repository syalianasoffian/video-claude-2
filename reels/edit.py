"""Edit decision list for the MRTT Takaful reel.
Source times (s) come from a word-level transcript of the original talking-head clip.
Writes build/reels/timeline.json, consumed by overlay.html (graphics), frames.py (video) and audio.py.
"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build", "reels"); os.makedirs(B, exist_ok=True)

FPS = 30
COVER = 1.0          # hook cover before the talk starts
ENDING = 1.0         # follow / like / share card
# kept ranges of the source (dead air at head/tail + small pauses trimmed)
KEEP = [(0.56, 41.50), (41.64, 48.18), (48.33, 56.22), (56.40, 57.92)]

def src2out(s):
    acc = COVER
    for a, b in KEEP:
        if s < a: return acc
        if s <= b: return acc + s - a
        acc += b - a
    return acc

MAIN = sum(b - a for a, b in KEEP)
DUR = round(COVER + MAIN + ENDING, 3)

# word, src_start, src_end   (transcript corrected by hand)
WORDS = json.load(open(os.path.join(B, "words_raw.json")))
# wording corrections requested by the speaker: replace the words spoken in [a, b) (src s) with new subtitle words
REPLACE = [
    (26.22, 31.02, [("Suami", 26.22, 26.92), ("yang", 26.92, 27.08), ("bijak", 27.08, 27.54), ("akan", 27.54, 28.06),
                    ("mohon", 28.06, 29.02), ("MLTT", 29.02, 30.26), ("Takaful.", 30.26, 31.02)]),
    (46.68, 50.96, [("Sebab", 46.68, 47.56), ("itu", 47.56, 47.84), ("ramai", 47.84, 48.98), ("yang", 48.98, 49.10),
                    ("memohon", 49.10, 49.76), ("MLTT", 49.76, 50.40), ("Takaful.", 50.40, 50.96)]),
]
for a, b, new in REPLACE:
    i = next(k for k, w in enumerate(WORDS) if w[1] >= a - .01)
    j = next(k for k, w in enumerate(WORDS) if w[1] >= b - .01)
    WORDS[i:j] = [[w, s0, s1, 1.0] for w, s0, s1 in new]
FIX = {"lamsam": "lump sum", "paling": "paling"}
KEY = {  # highlighted key phrases (lower-case, punctuation stripped)
    "rumah", "stop", "term", "mrtt", "10", "35", "tahun", "merisaukan", "isteri", "terbeban",
    "hutang", "bank", "meninggal", "dunia", "hilang", "upaya", "kekal", "bijak", "takaful",
    "tetap", "menurun", "harta", "mltt", "lump sum", "cash", "instant", "pusaka", "claim", "esok", "free", "consultation", "dm"}

words = []
for i, (w, a, b, *_ ) in enumerate(WORDS):
    w = FIX.get(w.lower(), w)
    if w == "Paling" and i and False: pass
    clean = w.lower().strip(".,?!")
    words.append({"w": w, "t0": round(src2out(a), 3), "t1": round(src2out(b), 3), "key": clean in KEY})

# subtitle pages: number of words per caption page (phrase-based, hand-tuned)
COUNTS = [3, 2, 2, 2, 3, 2, 3, 3, 2, 3, 3, 2, 2, 4, 2, 2, 2, 2, 3, 3, 3, 2, 2, 2, 2,
          3, 2, 2, 2, 2, 2, 3, 2, 2, 2, 2, 2, 2, 3, 3, 2, 3, 3, 2, 2, 4, 3, 2, 3, 3, 1]
assert sum(COUNTS) == len(words), (sum(COUNTS), len(words))
pages, i = [], 0
for c in COUNTS:
    pages.append(words[i:i + c]); i += c
for p in pages:  # strip trailing punctuation for display except '?'
    for x in p: x["d"] = x["w"].rstrip(".,") .upper()
subs = []
for i, p in enumerate(pages):
    end = pages[i + 1][0]["t0"] if i + 1 < len(pages) else p[-1]["t1"] + .3
    end = min(end, p[-1]["t1"] + .6)
    subs.append({"t0": p[0]["t0"], "t1": round(end, 3), "words": p})

S = lambda s: round(src2out(s), 3)
# scene key times (output seconds) for the motion graphics
T = {
    "start": COVER, "rumah": S(0.88), "stop": S(1.62),
    "terlepas": S(3.30), "sign1": S(4.76), "sign2": S(5.34), "sign3": S(5.66), "term": S(6.90),
    "setahun": S(7.72), "tersedar": S(10.44), "mrtt": S(11.24), "cover10": S(13.24), "full35": S(15.0), "t35": S(15.54),
    "merisau": S(17.8), "isteri": S(19.68), "terbeban": S(20.6), "hutang": S(21.48), "meninggal": S(23.9), "hilang": S(24.92),
    "bijak": S(26.22), "apply": S(28.52), "mrttTak": S(29.02),
    "coverage": S(31.2), "menurun": S(32.58), "lumpsum": S(33.22), "isteriTerima": S(34.5), "bukanBank": S(35.78),
    "ketiga": S(37.68), "baki": S(40.32), "instant": S(43.22), "pusaka": S(45.24),
    "sebab": S(46.68), "mohon": S(49.1), "baru": S(51.26), "esok": S(52.72), "claim": S(55.44),
    "dm": S(56.16), "endMain": COVER + MAIN, "end": DUR,
}
# punch-in zooms: (src start, src end, amount)
PUNCH = [(1.55, 2.32, .07), (11.2, 16.7, .05), (16.68, 19.0, .08), (23.85, 26.16, .06), (26.22, 31.02, .05),
         (35.7, 37.2, .07), (48.9, 51.0, .05), (52.7, 56.1, .06), (56.4, 57.92, .08)]
punch = [(S(a), S(b), k) for a, b, k in PUNCH]

json.dump({"fps": FPS, "duration": DUR, "cover": COVER, "ending": ENDING, "main": MAIN, "keep": KEEP,
           "T": T, "subs": subs, "punch": punch, "coverSrc": 1.36},
          open(os.path.join(B, "timeline.json"), "w"), ensure_ascii=False, indent=1)
print("duration", DUR, "subs", len(subs))
for s in subs: print(f'{s["t0"]:6.2f}-{s["t1"]:6.2f}', " ".join(w["d"] + ("*" if w["key"] else "") for w in s["words"]))
