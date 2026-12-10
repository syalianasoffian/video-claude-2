"""Music bed + SFX for the Medical Card explainer -> build/mix.wav (reuses synth helpers from src/audio.py)."""
import os, sys, wave
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from audio import SR, env, whoosh, pop, ding, boom, riser, shimmer, coin, music, thud

DUR = 29.5
n = int(DUR * SR)
sfx = np.zeros((n, 2))

def put(sig, t, g=1.0, pan=0.5):
    o = int(t * SR); m = min(len(sig), n - o)
    if m > 0:
        sfx[o:o + m, 0] += sig[:m] * g * (1 - pan) * 2 ** .5
        sfx[o:o + m, 1] += sig[:m] * g * pan * 2 ** .5

# 1 hook: card slam + sparkle, professions pop
put(whoosh(.5), 0.0, .6); put(boom(.9, 58), .35, .6); put(shimmer(1.4, 1175), .4, .8)
for i, t in enumerate([1.5, 1.95, 2.6, 3.0]): put(pop(700 + 120 * i), t, .8, .3 + .13 * i)
# 2 RM3 juta: riser with counter, coins, stamp
put(whoosh(.5), 3.55, .5); put(riser(2.1), 4.1, .5)
for i in range(12): put(coin(2300 + 150 * (i % 3)), 4.3 + i * .14, .8, .2 + .05 * i)
put(boom(1.0, 52), 6.35, .7); put(ding(1320), 6.4, .8)
# 3 room + tag
put(whoosh(.5), 8.25, .5); put(pop(600), 8.75, .7); put(ding(988, .7), 9.85, .6); put(coin(2600), 10.9, 1)
put(pop(900), 10.45, .6)
# 4 tiles tick
put(whoosh(.5), 12.05, .5)
for i in range(15): put(pop(800 + 40 * i, .1), 12.45 + i * .13, .55, .2 + .04 * i)
put(ding(1175, .8), 14.4, .6); put(pop(700), 14.95, .7, .3); put(pop(820), 15.7, .7, .7)
# 5 bonus
put(whoosh(.5), 16.6, .5); put(pop(700), 16.75, .7, .3); put(whoosh(.4), 17.15, .4, .7); put(pop(900), 17.65, .7, .7)
for i in range(5): put(pop(500 + 90 * i, .14), 17.9 + i * .18, .6)
for i in range(8): put(coin(2400 + 160 * (i % 3)), 18.5 + i * .13, .8, .4)
put(ding(1320), 19.6, .7)
# 6 three benefits
put(whoosh(.5), 20.65, .5)
for t, f in [(20.9, 784), (22.05, 988), (22.85, 1175)]: put(pop(f), t, .8); put(ding(f * 1.5, .5), t + .05, .35)
put(thud(.3), 23.25, .5)
# 7 checklist + CTA
put(whoosh(.6), 24.45, .5)
for i in range(5): put(ding(1046 * 1.06 ** i, .5), 24.85 + i * .22, .45, .3 + .1 * i)
put(boom(1.0, 55), 27.15, .55); put(shimmer(2.0, 1318), 27.2, .9)
for k in range(2): put(pop(1200, .08), 28.15 + k * .9, .7)

mus = music(DUR) * env(n, .2, 1.2)[:, None]
mix = sfx * .6 + mus * 1.1
mix = mix / np.max(np.abs(mix)) * .89
os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build"), exist_ok=True)
w = wave.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "mix.wav"), "w")
w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close()
print("mix ok")
