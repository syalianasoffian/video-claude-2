"""Hibah Takaful infographic — audio + timeline prep.

1. Enhance the original narration (denoise, lift quiet words, presence EQ, loudness).
2. Shorten long silences (dead air) so the pacing is tight.
3. Re-map the word timestamps (src/transcript.json) to the new timeline.
4. Build build/timeline.json (cover + narration + 1 s ending) and build/mix.wav (voice + SFX + soft bed).
"""
import json, os, subprocess, sys, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
B = os.path.join(ROOT, "build")
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "src"))
import audio as fx  # SFX synth helpers from the earlier project (whoosh, pop, ding, coin, ...)

SR = fx.SR
COVER = 1.0        # hook cover before narration starts
ENDING = 1.0       # follow / like / share card
MAX_PAUSE = 0.30   # any silence longer than this is shortened to this
FAST_PAUSE = 0.08  # pauses inside the sped-up "kenapa" section
FAST_RATE = 1.2    # speed of that section (pitch preserved)

# transcription fixes (by exact word, in order of appearance)
FIX = {" uang": " wang", " anda": " andai", " banyaknya.": " banyaknya!"}


def enhance():
    out = os.path.join(B, "voice_enh.wav")
    af = ",".join([
        "highpass=f=75", "lowpass=f=13000",
        "afftdn=nr=14:nf=-38:tn=1",                       # background hiss / room noise
        "speechnorm=e=6:r=0.0005:l=1",                    # lift the quiet / swallowed words
        "equalizer=f=220:t=q:w=1.2:g=-2",                 # less boxy
        "equalizer=f=3200:t=q:w=1.0:g=3",                 # presence / clarity
        "acompressor=threshold=-22dB:ratio=3:attack=4:release=90:makeup=2",
        "loudnorm=I=-15:TP=-1.5:LRA=6",
    ])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(B, "original.m4a"),
                    "-af", af, "-ac", "1", "-ar", str(SR), out], check=True)
    w = wave.open(out)
    return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def silences(x, words):
    """Silent regions = gaps between words that are also quiet in the signal."""
    hop = int(0.01 * SR)
    rms = np.sqrt(np.convolve(x ** 2, np.ones(hop) / hop, mode="same")[::hop])
    thr = 10 ** (-42 / 20)
    quiet = rms < thr
    gaps = []
    edges = [(0.0, words[0]["s"])] + [(a["e"], b["s"]) for a, b in zip(words, words[1:])] + [(words[-1]["e"], len(x) / SR)]
    for a, b in edges:
        # extend into the quiet frames around the gap (whisper word edges are approximate)
        ia, ib = int(a * 100), int(b * 100)
        while ia > 0 and quiet[ia - 1]: ia -= 1
        while ib < len(quiet) - 1 and quiet[ib]: ib += 1
        # only keep the part that is actually quiet
        seg = quiet[ia:ib]
        if seg.size and seg.mean() > 0.6 and (ib - ia) / 100 > MAX_PAUSE:
            gaps.append((ia / 100, ib / 100))
    merged = []
    for g in sorted(gaps):
        if merged and g[0] <= merged[-1][1]: merged[-1] = (merged[-1][0], max(merged[-1][1], g[1]))
        else: merged.append(g)
    return merged


def main():
    tr = json.load(open(os.path.join(HERE, "transcript.json")))
    words = [dict(w) for s in tr for w in s["words"]]
    for w in words:
        if w["w"] in FIX: w["w"] = FIX[w["w"]]
    voice = enhance()
    gaps = silences(voice, words)

    # fast section: "Agak-agak kenapa ... ditinggalkan." was halting → tighter pauses + slight speed-up
    fa = next(w for w in words if w["w"].strip() == "Agak")["s"] - 0.05
    fb = next(w for w in words if w["w"].strip() == "ditinggalkan.")["e"] + 0.05
    hop = int(0.01 * SR)
    db = 20 * np.log10(np.sqrt(np.convolve(voice ** 2, np.ones(hop) / hop, mode="same")[::hop]) + 1e-9)
    fast_gaps, i = [], int(fa * 100) + 1
    while i < int(fb * 100):
        if db[i] < -34:
            j = i
            while j < len(db) and db[j] < -34: j += 1
            if j - i >= 10: fast_gaps.append((i / 100, min(j, int(fb * 100)) / 100))
            i = j
        else: i += 1
    gaps = [g for g in gaps if not (fa <= g[0] and g[1] <= fb + 0.3)] + fast_gaps
    gaps = sorted(gaps)

    # keep-segments: everything except the middle of each long gap
    keep, cur = [], 0.0
    for a, b in gaps:
        if a <= 0.01:          # leading silence → cut completely (cover covers it)
            cur = max(0.0, b - 0.05); continue
        half = (FAST_PAUSE if fa <= a < fb else MAX_PAUSE) / 2
        if b - a <= 2 * half: continue
        keep.append((cur, a + half)); cur = b - half
    end_src = words[-1]["e"] + 0.25
    keep.append((cur, min(end_src, len(voice) / SR)))
    # split at the fast-section boundaries and tag each piece with its rate
    pieces = []
    for a, b in keep:
        cuts = sorted({a, b} | {c for c in (fa, fb) if a < c < b})
        for x, y in zip(cuts, cuts[1:]):
            if y - x > 0.02: pieces.append([x, y, FAST_RATE if fa <= x and y <= fb else 1.0])

    f = int(0.012 * SR)
    def faded(a, b):
        seg = voice[int(a * SR):int(b * SR)].copy()
        if len(seg) > 2 * f:
            seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
        return seg
    def stretch(x, rate):
        r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                            "-af", f"atempo={rate}", "-f", "f32le", "-"], input=x.astype(np.float32).tobytes(),
                           capture_output=True, check=True)
        return np.frombuffer(r.stdout, np.float32)

    # render voice; consecutive fast pieces are stretched together, actual ratio stored per piece
    chunks, k = [], 0
    while k < len(pieces):
        if pieces[k][2] == 1.0:
            seg = faded(*pieces[k][:2]); pieces[k][2] = 1.0; chunks.append(seg); k += 1; continue
        grp = []
        while k < len(pieces) and pieces[k][2] != 1.0: grp.append(k); k += 1
        raw = np.concatenate([faded(*pieces[g][:2]) for g in grp])
        st = stretch(raw, FAST_RATE); ratio = len(raw) / max(1, len(st))
        for g in grp: pieces[g][2] = ratio
        chunks.append(st)
    vo = np.concatenate(chunks)

    def tmap(t):
        acc = COVER
        for a, b, r in pieces:
            if t < a: return acc
            if t <= b: return acc + (t - a) / r
            acc += (b - a) / r
        return acc

    narr = len(vo) / SR
    total = COVER + narr + ENDING
    n = int(round(total * SR))
    out_voice = np.zeros(n, np.float32)
    out_voice[int(COVER * SR):int(COVER * SR) + len(vo)] = vo

    mw = [{"w": w["w"].strip(), "s": round(tmap(w["s"]), 3), "e": round(tmap(w["e"]), 3)} for w in words]
    tl = {"fps": 30, "W": 1080, "H": 1920, "cover": COVER, "narr_end": round(COVER + narr, 3),
          "duration": round(total, 3), "words": mw}
    json.dump(tl, open(os.path.join(B, "timeline.json"), "w"), ensure_ascii=False, indent=1)
    print(f"narration {words[-1]['e']:.1f}s -> {narr:.1f}s, total {total:.2f}s, {len(gaps)} pauses shortened")

    # ---------- SFX ----------
    sfx = np.zeros((n, 2))

    def put(sig, t, gain=1.0, pan=0.5):
        o = int(t * SR); m = min(len(sig), n - o)
        if m <= 0 or o < 0: return
        sfx[o:o + m, 0] += sig[:m] * gain * (1 - pan) * 2 ** 0.5
        sfx[o:o + m, 1] += sig[:m] * gain * pan * 2 ** 0.5

    def wt(text, k=0):
        norm = lambda x: "".join(ch for ch in x.lower() if ch.isalnum())
        hits = [w for w in mw if norm(w["w"]) == norm(text)]
        return hits[k]["s"]

    put(fx.boom(0.9, 55), 0.0, 0.5); put(fx.shimmer(1.2, 1175), 0.05, 0.6)
    put(fx.whoosh(0.6), COVER - 0.35, 0.45)
    for i in range(6): put(fx.coin(2300 + 150 * (i % 3)), COVER + 0.3 + i * 0.12, 0.6, 0.3 + 0.08 * i)
    put(fx.ding(1046), wt("bilion"), 0.4)
    scene_t = [wt("Agak"), wt("Antara"), wt("So"), wt("pertama"), wt("Kerana", 1), wt("kedua"),
               wt("ketiga"), wt("Apakah"), wt("Semua"), wt("Dan"), wt("Hibah", 4)]
    for i, t in enumerate(scene_t): put(fx.whoosh(0.5), t - 0.3, 0.35, 0.35 + 0.3 * (i % 2))
    for i, k in enumerate(["pertama", "kedua", "ketiga"]): put(fx.ding(1046 * 1.122 ** i, 0.7), wt(k) + 0.1, 0.35)
    for i, k in enumerate(["peguam", "legal", "stamp", "cairkan"]): put(fx.pop(700 + 90 * i), wt(k), 0.7, 0.4 + 0.07 * i)
    put(fx.thud(0.5), wt("Semua") + 0.1, 0.6)
    for i in range(8): put(fx.coin(2400 + 160 * (i % 3)), wt("instant", 1) + i * 0.09, 0.5, 0.3 + 0.05 * i)
    put(fx.shimmer(1.6, 988), wt("RM350"), 0.6); put(fx.pop(880), wt("RM90"), 0.8)
    put(fx.whoosh(0.5), COVER + narr - 0.3, 0.4); put(fx.shimmer(1.2, 1318), COVER + narr, 0.7)

    # soft ambient bed, ducked under the voice
    mus = fx.music(total) * 0.55
    venv = np.convolve(np.abs(out_voice), np.ones(int(0.2 * SR)) / int(0.2 * SR), mode="same")
    duck = 1 - 0.6 * np.clip(venv / 0.04, 0, 1)
    mix = out_voice[:, None] + sfx * 0.45 + mus * (duck * fx.env(n, 0.3, 1.0))[:, None] * 0.6
    mix /= max(1e-6, np.max(np.abs(mix))) / 0.9
    tmp = os.path.join(B, "mix_raw.wav")
    w = wave.open(tmp, "w"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.2:LRA=7",
                    "-ar", str(SR), os.path.join(B, "mix.wav")], check=True)
    print("mix written")


if __name__ == "__main__":
    main()
