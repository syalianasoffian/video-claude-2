"""Music bed + SFX for the one-poster version -> build/mix_poster.wav (synth helpers from src/audio.py)."""
import os, sys, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from audio import SR, env, whoosh, pop, ding, boom, riser, shimmer, coin, music

DUR = 30.0; n = int(DUR * SR); sfx = np.zeros((n, 2))
def put(sig, t, g=1.0, pan=.5):
    o = int(t * SR); m = min(len(sig), n - o)
    if m > 0: sfx[o:o+m, 0] += sig[:m]*g*(1-pan)*2**.5; sfx[o:o+m, 1] += sig[:m]*g*pan*2**.5

put(whoosh(.5), 0, .6); put(boom(.9, 58), .1, .6); put(shimmer(1.4, 1175), .2, .8)          # headline
for i in range(4): put(pop(700 + 120*i), 1.1 + i*.35, .8, .25 + .17*i)                        # professions
put(whoosh(.5), 2.9, .5); put(riser(2.0), 3.3, .45)                                             # RM3 juta
for i in range(10): put(coin(2300 + 150*(i % 3)), 3.4 + i*.18, .8, .2 + .06*i)
put(boom(1.0, 52), 5.3, .7); put(ding(1320), 5.35, .8)
for t, f in [(6.2, 784), (8.2, 880), (10.2, 988), (12.2, 1175)]:                                 # 4 cards
    put(whoosh(.4), t - .1, .35); put(pop(f), t + .1, .8); put(ding(f*1.5, .6), t + 1.1, .4)
for i in range(6): put(coin(2500), 10.5 + i*.15, .7, .6)
for t in [9.4, 9.75, 12.6, 12.95, 13.3]: put(pop(1100, .1), t, .6)
put(whoosh(.5), 14.3, .4); put(boom(1.0, 55), 14.9, .5); put(shimmer(2.0, 1318), 15.0, .8)   # CTA
for i, t in enumerate([16.4, 18.4, 20.4, 22.4, 24.4]): put(ding(1046*1.06**i, .6), t, .35, .3 + .1*i)  # spotlight
put(shimmer(2.2, 1175), 26.6, .8); put(pop(1200, .08), 27.2, .7)

mus = music(DUR) * env(n, .2, 1.5)[:, None]
mix = sfx*.6 + mus*1.1; mix = mix/np.max(np.abs(mix))*.89
w = wave.open(os.path.join(HERE, "build", "mix_poster.wav"), "w"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((mix*32767).astype(np.int16).tobytes()); w.close(); print("mix ok")
