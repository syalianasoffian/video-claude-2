"""Soundtrack for the infographic. Output: build/info_mix.wav

Voice: the original narration, timing untouched, re-processed so quiet words come up
(dynaudnorm word-level levelling + compression), with clearer presence (EQ) and a
loudness-normalised result. Dead digital silences in the recording are filled with a
very low room tone and a soft music bed that ducks under the voice, so the track never
drops to "nothing". UI sound effects sit lower than the voice and duck too.
Everything starts after the COVER seconds of cover.
"""
import os, sys, subprocess, wave
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from audio import whoosh, pop, ding, coin, riser, music, lp, SR  # reuse the synth helpers

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build")
COVER = 1.5
DUR = COVER + 52.6
rng = np.random.default_rng(3)

VOICE_CHAIN = ",".join([
    "highpass=f=75",
    "equalizer=f=220:t=q:w=1.2:g=-2.5",      # less boxiness
    "equalizer=f=3200:t=q:w=1.0:g=3.5",      # presence / intelligibility
    "equalizer=f=9000:t=h:w=0.7:g=2",        # air
    "dynaudnorm=f=100:g=7:p=0.92:m=14:r=0.35:s=8",  # lift quiet words
    "acompressor=threshold=-21dB:ratio=3.2:attack=4:release=90:makeup=2",
    "deesser=i=0.35",
    "loudnorm=I=-14:TP=-1.5:LRA=6",
    "alimiter=limit=0.89",
])


def read(path):
    w = wave.open(path)
    return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def level_words(voice):
    """Word-level levelling: any word more than 3 dB under the median word level is
    lifted (max +10 dB) with short fades, using the transcript's word timings."""
    import json
    words = json.load(open(os.path.join(B, "words.json")))
    db = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
    lv = [db(voice[int(s * SR):int(e * SR)]) for _, s, e in words]
    med = float(np.median(lv))
    g = np.ones_like(voice)
    for (w, s, e), l in zip(words, lv):
        boost = min(10.0, med - 3 - l)
        if boost <= 0: continue
        a, b = int(max(0, s - .03) * SR), int((e + .03) * SR)
        f = min(int(.03 * SR), (b - a) // 3)
        seg = np.full(b - a, 10 ** (boost / 20), np.float32)
        seg[:f] = np.linspace(1, seg[f], f); seg[-f:] = np.linspace(seg[f], 1, f)
        g[a:b] = np.maximum(g[a:b], seg)
        print(f"  lift '{w}' +{boost:.1f} dB")
    return np.clip(voice * g, -.95, .95)


def main():
    vp = os.path.join(B, "info_voice.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(B, "narration.m4a"), "-af", VOICE_CHAIN,
                    "-ac", "1", "-ar", str(SR), vp], check=True)
    voice = level_words(read(vp))

    N = int(DUR * SR); o = int(COVER * SR)
    v = np.zeros(N, np.float32); v[o:o + len(voice)] = voice[:N - o]

    # voice envelope (for ducking): 40 ms RMS, smoothed attack/release
    h = int(.02 * SR)
    rms = np.sqrt(np.convolve(v ** 2, np.ones(h) / h, mode="same"))
    act = np.clip((20 * np.log10(rms + 1e-9) + 45) / 15, 0, 1)   # 0 = silence, 1 = speech
    k = int(.25 * SR); act = np.convolve(act, np.ones(k) / k, mode="same")
    duck = 1 - .55 * np.clip(act * 1.5, 0, 1)                    # music -7 dB under speech

    # room tone: very low filtered noise so silences are never digital zero
    room = lp(rng.standard_normal(N), 1800).astype(np.float32) * 10 ** (-58 / 20) * 3

    bed = music(DUR).astype(np.float32) * .55
    bed[:o] *= np.linspace(.6, 1, o)[:, None]
    fade = int(1.5 * SR); bed[-fade:] *= np.linspace(1, 0, fade)[:, None]

    sfx = np.zeros((N, 2), np.float32)

    def put(sig, t, g=1.0, pan=.5):
        i = int((t + COVER) * SR)
        sig = sig[:max(0, N - i)] * g
        sfx[i:i + len(sig), 0] += sig * (1 - pan) ** .5
        sfx[i:i + len(sig), 1] += sig * pan ** .5

    put(riser(1.3), -1.4, .25)                                   # cover -> video
    for t in (0.0, 10.75, 15.0, 20.75, 26.65, 33.5, 47.2):
        put(whoosh(.55), t, .22)
    for t, f, pan in [(0.1, 700, .5), (1.1, 820, .35), (1.35, 900, .65), (2.35, 760, .35), (2.6, 840, .65), (5.2, 1000, .5),
                      (23.6, 900, .5), (24.2, 980, .5), (25.4, 1060, .5), (28.6, 800, .4), (30.4, 950, .6),
                      (36.9, 800, .5), (40.1, 860, .5), (43.85, 920, .5), (47.9, 900, .5), (48.3, 1000, .5)]:
        put(pop(f), t, .3, pan)
    put(pop(300, .2), 8.75, .55)
    put(ding(990), 9.95, .3)
    for t in (13.8, 39.3, 42.6, 47.1):
        put(ding(1320), t, .2)
    for i in range(3):
        put(coin(2400 + i * 300), 31.0 + i * .12, .25)
    sfx *= (1 - .4 * np.clip(act, 0, 1))[:, None]                # keep effects under the voice

    mix = np.stack([v, v], 1) + bed * duck[:, None] + sfx + room[:, None]
    peak = np.abs(mix).max()
    if peak > .97: mix *= .97 / peak
    out = os.path.join(B, "info_mix.wav")
    with wave.open(out, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    # final loudness: -14 LUFS / -1.5 dBTP (TikTok / Reels)
    tmp = out.replace(".wav", "_pre.wav"); os.replace(out, tmp)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=8",
                    "-ar", str(SR), out], check=True)
    os.remove(tmp)
    print("wrote", out)


if __name__ == "__main__":
    main()
