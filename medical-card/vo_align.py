"""Aligns the user's own voice-over (build/mc/vo_user.m4a) to the edit.

The VO is slower than the original AI voice, so instead of squeezing it into 30 s we
speed it up only slightly (TEMPO) and stretch the edit around it:
  * footage is time-remapped per sentence (raw footage is 60 fps -> smooth slow motion)
  * graphic cues are remapped per word (each raw word time -> the same word in the VO)
Outputs:
  build/mc/vo_aligned.wav  processed VO on the new timeline (t=0 = end of cover)
  build/mc/timemap.json    {dur, cover, footRaw, footNew, wordRaw, wordNew, words}
"""
import json, os, subprocess, wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build", "mc"); HERE = os.path.dirname(os.path.abspath(__file__))
SR, COVER, TEMPO, GAP, LEAD, TAIL = 48000, 1.0, 1.1, 0.28, 0.1, 1.1


def merged(path):
    o = []
    for w in json.load(open(path)):
        if w[2].startswith(",") and o: o[-1][1] = w[1]; o[-1][2] += w[2]
        else: o.append(list(w))
    return o


orig = merged(os.path.join(HERE, "words.json"))      # raw-footage timings + correct spelling
user = merged(os.path.join(HERE, "vo_words.json"))   # timings in the user's recording
assert len(orig) == len(user)
ends = [i for i, w in enumerate(orig) if w[2].endswith((".", "?")) and w[2] != "Berminat?"]
sents = []; s0 = 0
for e in ends: sents.append((s0, e)); s0 = e + 1

# processed user VO (mono, SR)
tmp = os.path.join(B, "_vo.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(B, "vo_user.m4a"), "-af",
                "highpass=f=80,afftdn=nf=-45,equalizer=f=180:t=o:w=1:g=1.5,equalizer=f=4500:t=o:w=1.5:g=1.5,"
                "deesser=i=0.35,acompressor=threshold=-21dB:ratio=2.5:attack=8:release=140:knee=6,"
                "loudnorm=I=-15:TP=-1.5:LRA=8", "-ac", "1", "-ar", str(SR), tmp], check=True)
w = wave.open(tmp); vo = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def rms_min(a, b):
    """quietest 20 ms point between a and b seconds"""
    a, b = int(a * SR), int(b * SR); hop = int(.01 * SR); best, bt = 9, a
    for i in range(a, max(a + 1, b - 2 * hop), hop):
        r = np.sqrt((vo[i:i + 2 * hop] ** 2).mean())
        if r < best: best, bt = r, i + hop
    return bt / SR


# cut points between sentences at the quietest spot
cuts = [max(0, user[0][0] - .08)]
for (a, e), (s, _) in zip(sents, sents[1:]):
    cuts.append(rms_min(user[e][1] - .1, user[s][0] + .25))
cuts.append(min(len(vo) / SR, user[-1][1] + .25))


def stretch(x, k):
    p = os.path.join(B, "_seg.wav")
    with wave.open(p, "w") as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-af", f"atempo={k}", "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(out, np.int16).astype(np.float32) / 32768


segs, pos, wordNew, footRaw, footNew = [], LEAD, [None] * len(orig), [0.0], [0.0]
for si, (a, e) in enumerate(sents):
    c0, c1 = cuts[si], cuts[si + 1]
    seg = stretch(vo[int(c0 * SR):int(c1 * SR)], TEMPO)
    n = len(seg); f = np.ones(n); r = int(.015 * SR); f[:r] = np.linspace(0, 1, r); f[-r:] = np.linspace(1, 0, r)
    segs.append((pos, seg * f))
    for i in range(a, e + 1):
        wordNew[i] = [round(pos + (user[i][0] - c0) / TEMPO, 3), round(pos + (user[i][1] - c0) / TEMPO, 3), orig[i][2]]
    ns, ne = wordNew[a][0], wordNew[e][1]
    if si == 0: footRaw[0], footNew[0] = 0.0, 0.0
    else: footRaw.append(orig[a][0]); footNew.append(ns)
    pos += n / SR + GAP
dur_new = wordNew[-1][1] + TAIL
footRaw.append(30.0); footNew.append(dur_new)

total = np.zeros(int(dur_new * SR) + SR)
for p, s in segs: i = int(p * SR); total[i:i + len(s)] += s[:len(total) - i]
total = total[:int(dur_new * SR)]
with wave.open(os.path.join(B, "vo_aligned.wav"), "w") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(total, -1, 1) * 32767).astype(np.int16).tobytes())

tm = dict(cover=COVER, dur=round(COVER + dur_new, 3), footRaw=footRaw, footNew=[round(x, 3) for x in footNew],
          wordRaw=[w[0] for w in orig], wordNew=[w[0] for w in wordNew], words=wordNew)
json.dump(tm, open(os.path.join(B, "timemap.json"), "w"))
print("duration", tm["dur"], "\nfoot", list(zip(footRaw, tm["footNew"])))
print("speed", [round((footRaw[i + 1] - footRaw[i]) / (tm["footNew"][i + 1] - tm["footNew"][i]), 2) for i in range(len(footRaw) - 1)])
