"""Voice enhancement, pause tightening, timeline + soundtrack for the 9:16 Takaful reel.

Inputs : reels/assets/narration.m4a, reels/data/transcript.json (Whisper word timings)
Outputs: build/reels/timeline.json, build/reels/mix.wav
"""
import json, os, re, subprocess, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "build", "reels")
os.makedirs(OUT, exist_ok=True)
SR = 48000
FPS = 30
COVER = 1.0          # hook cover before narration
ENDING = 1.0         # follow / like / share card
MUSIC_DB = -17       # music bed level vs. speech (before ducking)
rng = np.random.default_rng(11)

# ---------------------------------------------------------------- voice
def enhanced_voice():
    """Denoise, lift buried words (dynaudnorm + compression), presence EQ."""
    path = os.path.join(OUT, "voice_enh.wav")
    chain = ",".join([
        "highpass=f=75",
        "afftdn=nf=-28:tn=1",
        "equalizer=f=250:t=q:w=1:g=-2.5",        # less boxy
        "equalizer=f=3200:t=q:w=1.2:g=3.5",      # clarity / presence
        "equalizer=f=9000:t=q:w=1:g=1.5",        # air
        "dynaudnorm=f=120:g=5:p=0.92:m=14:r=0.6",  # raises quiet syllables / phrase endings
        "acompressor=threshold=-24dB:ratio=3.5:attack=4:release=90:makeup=2",
        "alimiter=limit=0.89",
    ])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(HERE, "assets", "narration.m4a"),
                    "-af", chain, "-ac", "1", "-ar", str(SR), path], check=True)
    w = wave.open(path)
    return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def silences():
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", os.path.join(HERE, "assets", "narration.m4a"),
                        "-af", "silencedetect=n=-40dB:d=0.25", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    return list(zip(st, en))


def kept_segments(total):
    """Cut long pauses down to ~0.3 s so the narration never 'goes quiet'."""
    keep, cur = [], 0.0
    for s, e in silences():
        if s <= 0.01:                       # leading silence
            cur = max(0.0, e - 0.08); continue
        if e - s > 0.32:
            keep.append((cur, s + 0.14)); cur = e - 0.16
    keep.append((cur, min(total, cur + 999)))
    return keep


def make_map(keep):
    outs, o = [], 0.0
    for a, b in keep:
        outs.append((a, b, o)); o += b - a
    def m(t):
        for a, b, oo in outs:
            if t < a: return oo
            if t <= b: return oo + t - a
        return o
    return m, o


# ---------------------------------------------------------------- text
FIX = {"keuangan": "kewangan", "keuangan?": "kewangan?", "keuangan.": "kewangan."}

def words_fixed(segs, m):
    """Flatten, correct spelling, merge Whisper splits. Times are output (video) seconds."""
    raw = []
    for si, s in enumerate(segs):
        for w in s["words"]:
            raw.append({"w": w["w"].strip(), "s": m(w["s"]) + COVER, "e": m(w["e"]) + COVER, "seg": si})
    out, i = [], 0
    while i < len(raw):
        w = dict(raw[i]); nx = raw[i + 1]["w"] if i + 1 < len(raw) else ""
        if w["w"] == "tak" and nx.startswith("careful"):
            w["w"] = "Takaful" + nx[len("careful"):]; w["e"] = raw[i + 1]["e"]; i += 1
        elif w["w"] == "Kalau" and nx == "lah":
            w["w"] = "Kalaulah"; w["e"] = raw[i + 1]["e"]; i += 1
        elif nx.startswith("-nya") or nx.startswith(",000"):
            w["w"] += nx; w["e"] = raw[i + 1]["e"]; i += 1
        w["w"] = FIX.get(w["w"], w["w"])
        out.append(w); i += 1
    return raw, out


def chunks(words, maxc=20):
    """Subtitle phrases: <= ~20 chars, break after punctuation."""
    res, cur = [], []
    for k, w in enumerate(words):
        if cur and (len(" ".join(x["w"] for x in cur + [w])) > maxc or cur[-1]["seg"] != w["seg"]):
            res.append(cur); cur = []
        cur.append(dict(w, i=k))
        if w["w"][-1] in ",.?":
            res.append(cur); cur = []
    if cur: res.append(cur)
    out = []
    for j, c in enumerate(res):
        nxt = res[j + 1][0]["s"] if j + 1 < len(res) else c[-1]["e"] + 0.4
        end = nxt if nxt - c[-1]["e"] < 0.6 else c[-1]["e"] + 0.35
        out.append({"s": c[0]["s"] - 0.05, "e": end, "words": [{"w": x["w"], "s": x["s"], "e": x["e"]} for x in c]})
    return out


# ---------------------------------------------------------------- sfx
def env(n, a, r):
    e = np.ones(n); a, r = int(a * SR), int(r * SR)
    if a: e[:a] = np.linspace(0, 1, a)
    if r: e[-r:] *= np.linspace(1, 0, r)
    return e

def bandnoise(n, lo, hi):
    X = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR)
    X[(f < lo) | (f > hi)] = 0
    y = np.fft.irfft(X, n); return y / (np.abs(y).max() + 1e-9)

def whoosh(d=0.5):
    n = int(d * SR); t = np.linspace(0, 1, n)
    return bandnoise(n, 400, 6000) * np.sin(np.pi * t) ** 2 * (0.4 + 0.6 * t) * 0.5

def pop(f=900, d=0.12):
    n = int(d * SR); t = np.arange(n) / SR
    fr = f * (1 + 0.6 * np.exp(-t * 60))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 35) * 0.5

def ding(f=1320, d=0.8):
    n = int(d * SR); t = np.arange(n) / SR
    y = sum(np.sin(2 * np.pi * f * k * t) * a for k, a in [(1, 1), (2.01, .35), (3.02, .12)])
    return y * np.exp(-t * 6) * 0.25

def tick(f=2400):
    n = int(0.04 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 120) * 0.25

def thunder(d=1.6):
    n = int(d * SR); t = np.arange(n) / SR
    return bandnoise(n, 30, 400) * np.exp(-t * 2.5) * (1 - np.exp(-t * 40)) * 0.8

def rain(d):
    n = int(d * SR)
    y = bandnoise(n, 1500, 9000) * 0.25 + bandnoise(n, 300, 1500) * 0.15
    return y * env(n, 0.6, 0.8)

def piano(f, d=2.2, vel=1.0):
    """Soft felt-piano note: decaying harmonics, gentle attack."""
    n = int(d * SR); t = np.arange(n) / SR
    y = sum(np.sin(2 * np.pi * f * k * t * (1 + 0.0004 * k * k)) * a * np.exp(-t * (2.2 + 1.3 * k))
            for k, a in [(1, 1), (2, .42), (3, .18), (4, .08)])
    return y * (1 - np.exp(-t * 300)) * vel


def music(total):
    """Warm, hopeful background score at 84 bpm: felt-piano arpeggios over Fmaj7-Dm7-Bbmaj7-C,
    soft string pad and sub bass. Mixed far below the narration (see main)."""
    n = int(total * SR); out = np.zeros((n, 2))
    beat = 60 / 84; bar = beat * 4
    prog = [  # (bass, pad notes, arpeggio notes)
        (87.31, [174.6, 220.0, 261.6, 329.6], [349.2, 440.0, 523.3, 659.3, 523.3, 440.0, 392.0, 440.0]),
        (73.42, [146.8, 220.0, 261.6, 349.2], [293.7, 349.2, 440.0, 523.3, 440.0, 349.2, 329.6, 349.2]),
        (58.27, [116.5, 233.1, 293.7, 349.2], [293.7, 349.2, 440.0, 587.3, 440.0, 349.2, 293.7, 349.2]),
        (65.41, [130.8, 196.0, 261.6, 329.6], [261.6, 329.6, 392.0, 523.3, 392.0, 329.6, 293.7, 329.6]),
    ]
    def add(sig, t0, gl, gr):
        o = max(0, int(t0 * SR)); k = min(len(sig), n - o)
        if k > 0:
            out[o:o + k, 0] += sig[:k] * gl; out[o:o + k, 1] += sig[:k] * gr
    nb = int(total / bar) + 1
    for i in range(nb):
        t0 = i * bar; bass, pad, arp = prog[i % 4]
        # pad: slow-attack detuned sines
        d = bar + 1.2; m = int(d * SR); tt = np.arange(m) / SR; e = env(m, 0.9, 1.1)
        for j, f in enumerate(pad):
            for det, (gl, gr) in [(-0.2, (0.7, 0.3)), (0.2, (0.3, 0.7))]:
                v = (np.sin(2 * np.pi * (f + det) * tt + j) + 0.12 * np.sin(4 * np.pi * (f + det) * tt)) * e * 0.035
                add(v, t0, gl, gr)
        # sub bass, two hits per bar
        for h in (0, 2):
            m = int(beat * 2 * SR); tt = np.arange(m) / SR
            add(np.sin(2 * np.pi * bass * tt) * np.exp(-tt * 1.5) * (1 - np.exp(-tt * 80)) * 0.16, t0 + h * beat, .5, .5)
        # piano arpeggio in eighths (sparser in the first bar)
        for k, f in enumerate(arp):
            if i == 0 and k % 2: continue
            vel = 0.13 * (1.0 if k % 4 == 0 else 0.75) * (0.9 + 0.2 * rng.random())
            pan = 0.35 + 0.3 * (k % 2)
            add(piano(f, 2.4, vel), t0 + k * beat / 2 + rng.normal(0, 0.006), 1 - pan, pan)
        # low piano chord on the downbeat
        for f in pad[1:]:
            add(piano(f, 3.0, 0.06), t0, .5, .5)
    # simple stereo "room": short decaying echoes
    for dl, g in [(0.083, 0.25), (0.131, 0.18), (0.197, 0.12)]:
        k = int(dl * SR); out[k:, 0] += out[:-k, 1] * g; out[k:, 1] += out[:-k, 0] * g
    return out / np.abs(out).max()


def main():
    segs = json.load(open(os.path.join(HERE, "data", "transcript.json")))
    v = enhanced_voice(); total_src = len(v) / SR
    keep = kept_segments(total_src); m, vlen = make_map(keep)
    raw, words = words_fixed(segs, m)
    voice_end = COVER + vlen
    end_start = round(voice_end + 0.1, 3)
    duration = round(end_start + ENDING, 3)

    # cue times by original word index (raw list)
    def W(i): return round(raw[i]["s"], 3)
    seg_start = [round(m(s["start"]) + COVER, 3) for s in segs]
    cues = {
        "think": W(5), "rumah": W(7), "bumbung": W(10), "keluarga": W(13), "hujan": W(15),
        "siapa": W(17), "risiko": W(23),
        "beli": W(25), "selamat": W(33), "selesa": W(34), "loan": W(40),
        "esok": W(45), "pencari": W(46), "takMampu": W(49), "meninggal": W(54),
        "hujanKewangan": W(59), "takDijangka": W(62),
        "mltt": W(64), "payung": W(69), "perlindungan": W(70),
        "bukan": W(74), "menghalang": W(76), "tetapi": W(80), "membantu": W(82), "kesan": W(85),
        "rm350": W(89), "serendah": W(91), "rm90": W(92), "sebulan": W(93),
        "dm": W(95), "konsultasi": W(98),
    }
    tl = {"fps": FPS, "cover": COVER, "endStart": end_start, "duration": duration,
          "segStart": seg_start, "cues": cues, "subs": chunks(words)}
    json.dump(tl, open(os.path.join(OUT, "timeline.json"), "w"), indent=1, ensure_ascii=False)

    # ------------------------------------------------ assemble
    n = int(duration * SR)
    voice = np.zeros(n)
    for a, b, o in [(a, b, mo) for (a, b), mo in zip(keep, [m(a) for a, _ in keep])]:
        ia, ib = int(a * SR), min(len(v), int(b * SR))
        clip = v[ia:ib] * env(ib - ia, 0.012, 0.012)
        oo = int((o + COVER) * SR); clip = clip[:max(0, n - oo)]
        voice[oo:oo + len(clip)] += clip

    sfx = np.zeros((n, 2))
    def put(sig, t, g=1.0, pan=0.5):
        o = int(t * SR); k = min(len(sig), n - o)
        if k > 0:
            sfx[o:o + k, 0] += sig[:k] * g * (1 - pan) * 1.41
            sfx[o:o + k, 1] += sig[:k] * g * pan * 1.41
    c = cues
    put(whoosh(0.45), 0.0, 0.7); put(ding(1568, 0.9), 0.12, 0.8)          # cover
    for s in seg_start[1:]: put(whoosh(0.4), s - 0.25, 0.45)             # scene transitions
    put(pop(800), c["think"], 0.7); put(pop(700), c["rumah"], 0.8); put(pop(950), c["bumbung"], 0.7)
    put(rain(c["mltt"] - c["hujan"] + 1.0) * np.concatenate([np.full(int((c["hujanKewangan"] - c["hujan"]) * SR), 0.45),
        np.full(int((c["mltt"] - c["hujanKewangan"] + 1.0) * SR) + 2, 0.85)])[:int((c["mltt"] - c["hujan"] + 1.0) * SR)],
        c["hujan"], 0.55)
    put(thunder(), c["risiko"], 0.7, 0.4)
    put(pop(1050), c["selamat"], 0.7, 0.35); put(pop(1250), c["selesa"], 0.7, 0.65)
    t0 = c["loan"]
    for k in range(14): put(tick(2200 + 60 * k), t0 + 0.1 + k * 0.06, 0.6)
    put(ding(1046), t0 + 1.0, 0.6)
    put(pop(500, 0.2), c["takMampu"], 0.8); put(pop(420, 0.25), c["meninggal"], 0.8)
    put(thunder(2.0), c["hujanKewangan"], 0.9, 0.6)
    put(whoosh(0.6), c["payung"] - 0.3, 0.6); put(ding(1318, 1.2), c["payung"], 0.8); put(ding(1975, 1.0), c["payung"] + 0.12, 0.5)
    put(pop(450, 0.2), c["menghalang"], 0.7, 0.3); put(ding(1174, 0.8), c["membantu"], 0.7, 0.7)
    for k in range(18): put(tick(2000 + 50 * k), c["rm350"] + k * 0.05, 0.55)
    put(ding(1568, 0.9), c["rm350"] + 0.95, 0.7); put(ding(1318, 0.8), c["rm90"] + 0.4, 0.6)
    put(pop(900), c["dm"], 0.7)
    put(whoosh(0.4), end_start - 0.2, 0.6); put(ding(1568, 0.8), end_start + 0.05, 0.6)

    # background music: level set relative to the voice so it never masks it
    mus = music(duration)
    rms = lambda a: np.sqrt(np.mean(a ** 2)) + 1e-9
    act = np.abs(voice) > 0.02
    v_rms = rms(voice[np.convolve(act, np.ones(4800), "same") > 0])
    mus *= v_rms / rms(mus) * 10 ** (MUSIC_DB / 20)          # MUSIC_DB below speech level
    k = int(0.25 * SR)
    venv = np.convolve(np.abs(voice), np.ones(k) / k, mode="same")
    duck = 1 - 0.45 * np.clip(venv / (v_rms * 0.6), 0, 1)    # dips a further ~5 dB while she speaks
    mix = voice[:, None] + sfx * 0.3 + mus * (duck * env(n, 0.05, 1.2))[:, None]
    mix = mix / np.abs(mix).max() * 0.89
    raw_path = os.path.join(OUT, "mix_raw.wav")
    w = wave.open(raw_path, "w"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close()
    # social-media loudness: -14 LUFS integrated, -1 dBTP
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw_path, "-af", "loudnorm=I=-14:TP=-1.2:LRA=9",
                    "-ar", str(SR), os.path.join(OUT, "mix.wav")], check=True)
    print(f"voice {total_src:.2f}s -> {vlen:.2f}s (pauses tightened); video {duration:.2f}s")


if __name__ == "__main__":
    main()
