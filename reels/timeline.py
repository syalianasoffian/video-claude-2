"""Edit decision list for the EPF-penama talking-head reel.

- KEEP: source ranges kept after removing dead air (from an energy scan of the voice).
- Subtitles: word timings from a Whisper transcript, spelling corrected, mapped to output time.
- ZOOM: punch-in keyframes (source time).
- CUES: when each motion-graphic scene starts (source time).
Writes build/timeline.json, read by the overlay renderer, the compositor and the audio mixer.
"""
import json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 30
COVER = 1.0     # hook cover before the video starts
ENDING = 1.0    # follow / DM end card

# source ranges kept (pauses between them removed)
KEEP = [(0.00, 12.63), (12.90, 13.23), (13.45, 16.04), (16.32, 20.17), (20.50, 24.07),
        (24.33, 32.38), (32.56, 35.72), (35.90, 39.40), (39.62, 47.67), (47.84, 54.66),
        (54.86, 58.34)]
KEEP = [(round(a * FPS) / FPS, round(b * FPS) / FPS) for a, b in KEEP]


def src2out(s):
    t = COVER
    for a, b in KEEP:
        if s < a:
            return t
        if s <= b:
            return t + (s - a)
        t += b - a
    return t


VIDEO_DUR = sum(b - a for a, b in KEEP)
DURATION = round((COVER + VIDEO_DUR + ENDING) * FPS) / FPS

# spelling fixes / merges of Whisper tokens: (src_start, src_end, text)
FIX = {
    (0.00, 0.22): "Baru-baru", (2.50, 3.50): "RM500,000", (8.84, 9.64): "100%",
    (10.76, 11.96): "RM500,000", (25.02, 26.00): "portion", (28.86, 30.08): "1/8",
    (36.14, 37.54): "RM500,000", (41.08, 41.74): "baki-baki", (49.52, 50.32): "beban-beban",
    (53.96, 54.62): "anak-anak",
}
KEYWORDS = {"viral", "rm500,000", "epf", "penamanya", "meninggal", "dunia", "100%", "pemilik", "penama",
            "pentadbir", "faraid", "portion", "1/8", "sahaja", "hibah", "takaful", "instant", "hutang",
            "kos", "beban-beban", "komitmen", "anak-anak", "gap", "bekerja", "pusaka"}


def words():
    raw = [w for s in json.load(open(os.path.join(ROOT, "reels/transcript.json"))) for w in s["words"]]
    out, used = [], set()
    for w in raw:
        s, e = round(w["s"], 2), round(w["e"], 2)
        hit = next((k for k in FIX if k[0] <= s + 1e-6 and e <= k[1] + 1e-6), None)
        if hit:
            if hit in used:
                continue
            used.add(hit)
            out.append([FIX[hit], hit[0], hit[1]])
        else:
            out.append([w["w"].strip(), s, e])
    return out


# caption pages: break after punctuation, at 4 words or ~22 characters
def pages(ws):
    pg, cur = [], []
    for w in ws:
        if cur and (len(cur) == 4 or sum(len(x[0]) + 1 for x in cur) + len(w[0]) > 22):
            pg.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.,?!]$", w[0]):
            pg.append(cur); cur = []
    if cur:
        pg.append(cur)
    # merge single-word tails into the previous page when short
    merged = []
    for p in pg:
        if merged and len(p) == 1 and len(merged[-1]) < 3 and not re.search(r"[.?!]$", merged[-1][-1][0]):
            merged[-1] += p
        else:
            merged.append(p)
    return merged


# punch-in zoom bumps (src_start, src_end, extra zoom)
ZOOM = [(0.30, 1.10, .10), (2.45, 4.10, .08), (8.80, 12.50, .12), (18.40, 20.10, .10),
        (28.55, 31.10, .14), (34.30, 37.60, .10), (46.60, 47.60, .09), (55.30, 58.30, .12)]

# motion-graphic scenes (id, src_start, src_end)
CUES = [
    ("viral", 0.15, 1.10), ("epf", 1.12, 6.20), ("question", 6.26, 12.60), ("concept", 12.80, 20.10),
    ("faraid", 20.50, 31.15), ("hibah", 31.16, 42.65), ("kos", 42.74, 47.60), ("beban", 47.84, 58.30),
]
# single-moment accents (id, src_time)
BEATS = [
    ("rm500", 2.50), ("penama", 4.54), ("pct", 8.84), ("pentadbir", 19.24), ("pemilik", 9.64),
    ("faraid", 22.46), ("isteri", 26.32), ("eighth", 28.86), ("hibah", 34.32), ("instant", 36.14),
    ("hutang", 41.74), ("kos", 47.12), ("komitmen", 50.32), ("anak", 53.16), ("gap", 55.36),
]


def main():
    ws = words()
    caps = []
    for p in pages(ws):
        caps.append({
            "s": round(src2out(p[0][1]), 3), "e": round(src2out(p[-1][2]), 3),
            "w": [{"t": w[0], "s": round(src2out(w[1]), 3), "e": round(src2out(w[2]), 3),
                   "k": re.sub(r"[.,?!]$", "", w[0]).lower() in KEYWORDS} for w in p],
        })
    # captions hold until the next page starts (max 0.6 s extra)
    for i, c in enumerate(caps):
        nxt = caps[i + 1]["s"] if i + 1 < len(caps) else c["e"] + .6
        c["e"] = round(min(nxt, c["e"] + .6), 3)

    # segment boundaries in output time (for alternating base zoom on jump cuts)
    seg, t = [], COVER
    for a, b in KEEP:
        seg.append({"src": [a, b], "out": [round(t, 4), round(t + b - a, 4)]})
        t += b - a

    tl = {
        "fps": FPS, "duration": DURATION, "cover": COVER, "ending": ENDING,
        "videoEnd": round(COVER + VIDEO_DUR, 4),
        "segments": seg,
        "captions": caps,
        "zoom": [[round(src2out(a), 3), round(src2out(b), 3), z] for a, b, z in ZOOM],
        "cues": {k: [round(src2out(a), 3), round(src2out(b), 3)] for k, a, b in CUES},
        "beats": {k: round(src2out(s), 3) for k, s in BEATS},
    }
    os.makedirs(os.path.join(ROOT, "build"), exist_ok=True)
    json.dump(tl, open(os.path.join(ROOT, "build/timeline.json"), "w"), ensure_ascii=False, indent=1)
    print(f"duration {DURATION:.2f}s  video {VIDEO_DUR:.2f}s  removed {58.68 - VIDEO_DUR:.2f}s")
    for c in caps:
        print(f"{c['s']:6.2f}-{c['e']:6.2f}  " + " ".join(("*" if w["k"] else "") + w["t"] for w in c["w"]))


if __name__ == "__main__":
    main()
