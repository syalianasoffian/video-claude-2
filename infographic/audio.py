"""Soundtrack for the infographic: the original narration (lightly cleaned and
loudness-normalised, timing untouched) + soft UI sound effects on the animation
cues. Output: build/info_mix.wav"""
import os, sys, subprocess, wave
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from audio import whoosh, pop, ding, coin, SR  # reuse the synth helpers

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build")
DUR = 52.6

voice_path = os.path.join(B, "info_voice.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(B, "narration.m4a"),
                "-af", "highpass=f=70,afftdn=nf=-28,acompressor=threshold=-20dB:ratio=2.5:attack=5:release=80,"
                       "loudnorm=I=-14:TP=-1.5:LRA=7", "-ac", "1", "-ar", str(SR), voice_path], check=True)
w = wave.open(voice_path)
voice = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768

N = int(DUR * SR)
mix = np.zeros((N, 2), np.float32)
mix[:len(voice), 0] += voice[:N]; mix[:len(voice), 1] += voice[:N]
sfx = np.zeros((N, 2), np.float32)

def put(sig, t, g=1.0, pan=.5):
    i = int(t * SR); sig = sig[:max(0, N - i)] * g
    sfx[i:i + len(sig), 0] += sig * (1 - pan) ** .5 * 1.4
    sfx[i:i + len(sig), 1] += sig * pan ** .5 * 1.4

# scene transitions
for t in (0.0, 10.75, 15.0, 20.75, 26.65, 33.5, 47.2):
    put(whoosh(.55), t, .35)
# pops on icons / cards
for t, f, pan in [(0.1, 700, .5), (1.1, 820, .35), (1.35, 900, .65), (2.35, 760, .35), (2.6, 840, .65), (5.2, 1000, .5),
                  (23.6, 900, .5), (24.2, 980, .5), (25.4, 1060, .5), (28.6, 800, .4), (30.4, 950, .6),
                  (36.9, 800, .5), (40.1, 860, .5), (43.85, 920, .5), (47.9, 900, .5), (48.3, 1000, .5)]:
    put(pop(f), t, .5, pan)
put(pop(300, .2), 8.75, .9)            # stamp
put(ding(990), 9.95, .5)              # question mark
for t in (13.8, 39.3, 42.6, 47.1):    # ticks on positive results / counters landing
    put(ding(1320), t, .35)
for i in range(3):
    put(coin(2400 + i * 300), 31.0 + i * .12, .35)
mix += sfx
peak = np.abs(mix).max()
if peak > .98: mix *= .98 / peak
out = os.path.join(B, "info_mix.wav")
with wave.open(out, "wb") as o:
    o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR)
    o.writeframes((mix * 32767).astype(np.int16).tobytes())
print("wrote", out)
