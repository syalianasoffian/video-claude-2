"""Subtitle pages + scene cue times for the 9:16 infographic explainer.

Word timings come from a word-level transcript of the uploaded narration
(build/words.json: [[word, start, end], ...]). Here spoken numbers are merged
into display tokens (e.g. "seratus lapan puluh ringgit" -> "RM180") and words
are grouped into short subtitle pages. Writes build/info_timeline.json.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DURATION = 54.1  # 1.5 s cover + 52.6 s explainer
FPS = 30

# word-index ranges whose text is replaced by one display token
MERGE = {
    (12, 13): "RM100", (17, 20): "RM180", (25, 26): "RM100.",
    (89, 92): "RM160", (96, 99): "RM1.5 juta", (107, 108): "RM1,000.",
}
FIX = {38: "Kedua,", 37: "tersebut.", 8: "quotation", 115: "quotation", 0: "Kalau"}

# indices of the (original) words that start a new subtitle page
BREAKS = [0, 5, 11, 14, 21, 27, 29, 33, 38, 41, 45, 50, 55, 59, 62, 65, 70, 74,
          77, 81, 86, 89, 94, 96, 100, 104, 107, 109, 113]

KEY = {"RM100", "RM180", "RM100.", "RM160", "RM1.5 juta", "RM1,000.", "jangan", "apa?",
       "coverage", "setahun", "caruman", "meningkat", "usia", "manfaat", "Hibah,", "TPD",
       "waiver", "bonus", "claim", "percuma", "premium", "limit", "tahunan"}


def build():
    raw = json.load(open(os.path.join(ROOT, "build", "words.json")))
    tokens, i = [], 0
    while i < len(raw):
        rng = next(((a, b) for (a, b) in MERGE if a == i), None)
        if rng:
            a, b = rng
            tokens.append({"i": a, "w": MERGE[rng], "s": raw[a][1], "e": raw[b][2]})
            i = b + 1
        else:
            tokens.append({"i": i, "w": FIX.get(i, raw[i][0]), "s": raw[i][1], "e": raw[i][2]})
            i += 1
    for t in tokens:
        t["key"] = t["w"] in KEY
    pages, cur = [], []
    for t in tokens:
        if t["i"] in BREAKS and cur:
            pages.append(cur); cur = []
        cur.append(t)
    pages.append(cur)
    caps = []
    for k, ws in enumerate(pages):
        nxt = pages[k + 1][0]["s"] if k + 1 < len(pages) else ws[-1]["e"] + 1.0
        end = min(nxt, ws[-1]["e"] + 0.6)
        caps.append({"s": round(ws[0]["s"] - 0.06, 3), "e": round(end - 0.02, 3),
                     "words": [{"w": w["w"], "s": w["s"], "e": w["e"], "key": w["key"]} for w in ws]})
    out = {"duration": DURATION, "fps": FPS, "captions": caps}
    with open(os.path.join(ROOT, "build", "info_timeline.json"), "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    return out


if __name__ == "__main__":
    for c in build()["captions"]:
        print(f'{c["s"]:6.2f}-{c["e"]:6.2f}  ' + " ".join(w["w"] for w in c["words"]))
