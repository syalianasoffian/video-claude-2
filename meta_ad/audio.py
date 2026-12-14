"""Voice clean-up + cut assembly + soft corporate music bed -> build/ad/mix.wav (48 kHz stereo)

Voice chain (ffmpeg): high-pass, FFT denoise, gentle expander (tames room tail/echo),
de-mud / presence / air EQ, compression, de-ess. The original voice is kept - no pitch or
timbre change. Music is synthesized here (royalty-free by construction) and ducked under the voice.
"""
import json, os, subprocess, numpy as np, wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build", "ad")
SR = 48000
tl = json.load(open(os.path.join(B, "timeline.json")))

def run(*a):
    subprocess.run(a, check=True)

def read_wav(p):
    w = wave.open(p); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return a.reshape(-1, w.getnchannels()).mean(1)

def write_wav(p, x):
    x = np.clip(x, -1, 1); w = wave.open(p, "wb")
    w.setnchannels(x.shape[1] if x.ndim > 1 else 1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()

# ------------------------------------------------------------------ voice
vp = os.path.join(B, "voice_proc.wav")
chain = ",".join([
    "highpass=f=85:p=2",
    "afftdn=nr=14:nf=-42:tn=1",                       # hiss / room noise
    "agate=threshold=0.018:ratio=1.8:range=0.35:attack=8:release=180",  # light expander: less room tail
    "equalizer=f=240:t=q:w=1.1:g=-2.5",              # de-mud
    "equalizer=f=140:t=q:w=0.9:g=1.2",               # a little warmth
    "equalizer=f=3200:t=q:w=1.2:g=2.2",              # presence / clarity
    "highshelf=f=9500:g=1.5",                        # air
    "acompressor=threshold=-21dB:ratio=3:attack=12:release=140:makeup=3dB:knee=4",
    "deesser=i=0.35:m=0.5:f=0.5",
    "alimiter=limit=0.89:attack=4:release=60",
])
run("ffmpeg", "-v", "error", "-y", "-i", os.path.join(B, "original.mov"), "-vn", "-ac", "1", "-ar", str(SR), "-af", chain, vp)
v = read_wav(vp)

N = int(round(tl["total"] * SR))
voice = np.zeros(N, np.float32)
F = int(0.012 * SR)                                   # 12 ms fades at each cut: no clicks
for s in tl["segments"]:
    a, b, o = int(s["src_in"] * SR), int(s["src_out"] * SR), int(s["out_in"] * SR)
    clip = v[a:b].copy()
    ramp = np.linspace(0, 1, F, dtype=np.float32)
    clip[:F] *= ramp; clip[-F:] *= ramp[::-1]
    voice[o:o + len(clip)] += clip[:N - o]

# ------------------------------------------------------------------ music bed
rng = np.random.default_rng(7)
BPM = 96; beat = 60 / BPM; bar = 4 * beat
t = np.arange(N) / SR
hz = lambda n: 440 * 2 ** ((n - 69) / 12)
# Cmaj9 - G6/B - Am9 - Fmaj9 (MIDI notes)
CH = [[48, 55, 64, 67, 71, 74], [47, 55, 62, 64, 67, 71], [45, 52, 60, 64, 67, 71], [41, 53, 57, 60, 64, 67]]
music = np.zeros(N, np.float32)

def add(sig, start):
    i = int(start * SR)
    if i >= N: return
    music[i:i + len(sig)] += sig[:N - i]

nbars = int(np.ceil(tl["total"] / bar)) + 1
for k in range(nbars):
    ch = CH[k % 4]; t0 = k * bar
    # pad: soft detuned sines, slow swell
    L = int((bar + 1.2) * SR); tt = np.arange(L) / SR
    envp = np.minimum(tt / 0.9, 1) * np.exp(-np.maximum(tt - bar, 0) / 0.5)
    pad = sum(np.sin(2 * np.pi * hz(n) * tt * d) for n in ch[1:5] for d in (0.998, 1.002)) / 8
    add((pad * envp * 0.11).astype(np.float32), t0)
    # bass: root, two half notes
    for h in range(2):
        L = int(2 * beat * SR); tt = np.arange(L) / SR
        e = np.minimum(tt / 0.02, 1) * np.exp(-tt / 1.1)
        add((np.sin(2 * np.pi * hz(ch[0] - 12 if ch[0] > 44 else ch[0]) * tt) * e * 0.22).astype(np.float32), t0 + h * 2 * beat)
    # soft piano-like pluck arpeggio, eighth notes
    arp = [ch[2], ch[3], ch[4], ch[5], ch[4], ch[3], ch[2], ch[3]]
    for j, n in enumerate(arp):
        L = int(1.2 * SR); tt = np.arange(L) / SR; f = hz(n + 12)
        e = np.minimum(tt / 0.004, 1) * np.exp(-tt / 0.38)
        s = (np.sin(2 * np.pi * f * tt) + 0.25 * np.sin(4 * np.pi * f * tt) + 0.08 * np.sin(6 * np.pi * f * tt)) * e
        add((s * 0.075 * (0.85 + 0.3 * rng.random())).astype(np.float32), t0 + j * beat / 2 + rng.normal(0, 0.004))
    # very soft shaker on off-beats
    for j in range(4):
        L = int(0.09 * SR); nz = rng.standard_normal(L).astype(np.float32)
        nz = np.diff(nz, prepend=0) * np.exp(-np.arange(L) / SR / 0.025)
        add(nz * 0.012, t0 + j * beat + beat / 2)

# small room reverb (FFT convolution with decaying noise)
irL = int(1.4 * SR); ir = rng.standard_normal(irL).astype(np.float32) * np.exp(-np.arange(irL) / SR / 0.35)
ir /= np.sqrt((ir ** 2).sum()); n2 = 1 << int(np.ceil(np.log2(N + irL)))
wet = np.fft.irfft(np.fft.rfft(music, n2) * np.fft.rfft(ir, n2), n2)[:N].astype(np.float32)
music = music + 0.35 * wet
music /= np.abs(music).max() + 1e-9

# ducking: music sits ~-30 dB under speech, rises gently on cover/end card
win = int(0.05 * SR)
envv = np.sqrt(np.convolve(voice ** 2, np.ones(win) / win, "same"))
act = (envv > 0.02).astype(np.float32)
sm = int(0.35 * SR); act = np.convolve(act, np.ones(sm) / sm, "same")
gain = 10 ** ((-30 + (1 - act) * 6) / 20)              # -30 dB under voice, -24 dB in gaps
open_ = np.clip(1 - (t - tl["cover"]) / 0.6, 0, 1)      # a bit louder on the cover
endc = np.clip((t - tl["endcard"]) / 0.6, 0, 1)
gain = gain * (1 + 1.0 * open_ + 1.2 * endc)
fade_in = np.clip(t / 0.25, 0, 1); fade_out = np.clip((tl["total"] - t) / 1.4, 0, 1)
music = music * gain * fade_in * fade_out

mix = voice + music
st = np.stack([mix, mix], 1)
raw = os.path.join(B, "mix_raw.wav"); write_wav(raw, st * 0.9)
# final loudness: -16 LUFS integrated, -1.5 dBTP (social / Meta friendly)
meas = subprocess.run(["ffmpeg", "-i", raw, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                      capture_output=True, text=True).stderr
mj = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
ln = ("loudnorm=I=-16:TP=-1.5:LRA=11:linear=true:measured_I={input_i}:measured_TP={input_tp}:"
      "measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}").format(**mj)
run("ffmpeg", "-v", "error", "-y", "-i", raw, "-af", ln, "-ar", str(SR), os.path.join(B, "mix.wav"))
print("mix.wav", round(N / SR, 2), "s")
