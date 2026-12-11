"""Soundtrack: cleaned + levelled original voice (pauses cut per the EDL), a soft
synthesized background track that ducks under the voice, and a few subtle SFX.
Output: build/mix.wav (48 kHz stereo)."""
import json, os, subprocess, wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build")
SR = 48000
rng = np.random.default_rng(3)
TL = json.load(open(os.path.join(B, "timeline.json")))


def read_wav(p):
    w = wave.open(p)
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return x.reshape(-1, w.getnchannels()).mean(1)


def ff(src, dst, af):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", af, "-ac", "1", "-ar", str(SR), dst], check=True)


def write_wav(p, x):
    x = np.clip(x, -1, 1)
    w = wave.open(p, "wb"); w.setnchannels(x.shape[1] if x.ndim == 2 else 1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()


# ---------------- voice ----------------
def voice():
    raw = os.path.join(B, "voice_raw.wav")
    ff(os.path.join(B, "source.mov"), raw, "anull")
    x = read_wav(raw)
    fade = int(.012 * SR)
    parts = []
    for a, b in [s["src"] for s in TL["segments"]]:
        seg = x[int(a * SR):int(b * SR)].copy()
        seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
        parts.append(seg)
    cut = os.path.join(B, "voice_cut.wav"); write_wav(cut, np.concatenate(parts))
    clean = os.path.join(B, "voice_clean.wav")
    # denoise -> tone (less mud, more presence) -> lift quiet / trailing words -> even out -> loudness
    ff(cut, clean,
       "highpass=f=85,lowpass=f=14000,afftdn=nf=-28:tn=1,"
       "equalizer=f=220:t=q:w=1.2:g=-2.5,equalizer=f=3200:t=q:w=1.4:g=3,equalizer=f=9000:t=q:w=1:g=1.5,"
       "deesser=i=0.35,"
       "dynaudnorm=f=120:g=7:p=0.92:m=12:r=0.6,"
       "acompressor=threshold=-21dB:ratio=3.2:attack=4:release=90:makeup=2,"
       "alimiter=limit=0.92,loudnorm=I=-14:TP=-1.5:LRA=6")
    return read_wav(clean)


# ---------------- music ----------------
def midi(n): return 440 * 2 ** ((n - 69) / 12)


def piano(f, d, vel=1.0):
    n = int(d * SR); t = np.arange(n) / SR
    env = np.exp(-t * 3.2) * (1 - np.exp(-t * 400))
    y = (np.sin(2 * np.pi * f * t) + .35 * np.sin(4 * np.pi * f * t) * np.exp(-t * 5)
         + .12 * np.sin(6 * np.pi * f * t) * np.exp(-t * 8))
    return y * env * vel


def pad(freqs, d):
    n = int(d * SR); t = np.arange(n) / SR
    y = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.11):
            ph = rng.uniform(0, 2 * np.pi)
            y += np.sin(2 * np.pi * f * (1 + det / 100) * t + ph) + .18 * np.sin(4 * np.pi * f * (1 + det / 100) * t + ph)
    a = min(int(.9 * SR), n // 2)
    env = np.ones(n); env[:a] = np.linspace(0, 1, a) ** 2; env[-a:] *= np.linspace(1, 0, a) ** 2
    return y * env / (len(freqs) * 3)


def reverb(x, secs=2.2, mix=.28):
    n = int(secs * SR); t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-t * 3.0)
    ir[:int(.02 * SR)] *= np.linspace(0, 1, int(.02 * SR))
    L = len(x) + n
    nfft = 1 << (L - 1).bit_length()
    wet = np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), nfft)[:len(x)]
    wet /= np.abs(wet).max() + 1e-9; wet *= np.abs(x).max()
    return x * (1 - mix) + wet * mix


def music(dur):
    bpm = 84; beat = 60 / bpm; bar = beat * 4
    # Dmaj9 - Bm9 - Gmaj9 - A6sus (calm, optimistic)
    chords = [[50, 57, 61, 64, 66], [47, 54, 57, 61, 62], [43, 50, 54, 57, 62], [45, 52, 54, 59, 62]]
    n = int((dur + 3) * SR)
    L = np.zeros(n); R = np.zeros(n)
    nb = int(dur / bar) + 2
    for b in range(nb):
        ch = chords[b % 4]; t0 = b * bar; i0 = int(t0 * SR)
        if i0 >= n: break
        p = pad([midi(m + 12) for m in ch[1:4]], bar + .9)
        j = min(n, i0 + len(p)); L[i0:j] += .5 * p[:j - i0]; R[i0:j] += .5 * p[:j - i0]
        bs = piano(midi(ch[0] - 12), bar, .55)
        j = min(n, i0 + len(bs)); L[i0:j] += bs[:j - i0]; R[i0:j] += bs[:j - i0]
        # gentle arpeggio, 8th notes
        arp = [ch[1] + 12, ch[2] + 12, ch[3] + 12, ch[4] + 12, ch[3] + 12, ch[2] + 12, ch[4] + 12, ch[3] + 24]
        for k, m in enumerate(arp):
            ti = int((t0 + k * beat / 2) * SR)
            if ti >= n: break
            y = piano(midi(m), 1.6, .32 if k % 2 == 0 else .22)
            j = min(n, ti + len(y)); pan = .5 + .25 * np.sin(k)
            L[ti:j] += y[:j - ti] * (1 - pan); R[ti:j] += y[:j - ti] * pan
    # soft shaker on off-beats
    for k in range(int(dur / (beat / 2)) + 4):
        ti = int(k * beat / 2 * SR); m = int(.06 * SR)
        if ti + m >= n: break
        y = rng.standard_normal(m) * np.exp(-np.arange(m) / SR * 60)
        y = np.diff(y, prepend=0) * (.035 if k % 2 else .018)
        L[ti:ti + m] += y * .8; R[ti:ti + m] += y
    L, R = reverb(L), reverb(R)
    st = np.stack([L, R], 1)[:int(dur * SR)]
    return st / np.abs(st).max()


def whoosh(d=.5, up=True):
    n = int(d * SR); t = np.linspace(0, 1, n)
    y = rng.standard_normal(n)
    # moving band-pass via two one-pole filters (vectorised approximation with FFT segments)
    out = np.zeros(n); seg = 512
    for i in range(0, n, seg):
        c = 400 + 4500 * ((t[i] if up else 1 - t[i]) ** 1.6)
        s = y[i:i + seg]; S = np.fft.rfft(s, seg); f = np.fft.rfftfreq(seg, 1 / SR)
        S *= np.exp(-((f - c) / (c * .7)) ** 2)
        out[i:i + seg] = np.fft.irfft(S, seg)[:len(s)]
    return out * np.sin(np.pi * t) ** 2 / (np.abs(out).max() + 1e-9)


def chime(f=1318.5, d=1.2):
    n = int(d * SR); t = np.arange(n) / SR
    y = (np.sin(2 * np.pi * f * t) + .5 * np.sin(2 * np.pi * f * 2.01 * t) * np.exp(-t * 6)) * np.exp(-t * 4) * (1 - np.exp(-t * 900))
    return y


def place(buf, y, t, g):
    i = int(t * SR); j = min(len(buf), i + len(y))
    if i < 0 or i >= len(buf): return
    if buf.ndim == 2: buf[i:j] += (y[:j - i] * g)[:, None]
    else: buf[i:j] += y[:j - i] * g


def main():
    dur = TL["duration"]; N = int(dur * SR)
    v = voice()
    vt = np.zeros(N); i0 = int(TL["cover"] * SR); vt[i0:i0 + len(v)] = v[:N - i0]

    m = music(dur)
    # duck: voice envelope per 10 ms block, fast attack / slow release
    blk = SR // 100; nb = N // blk + 1
    pad_ = np.zeros(nb * blk); pad_[:N] = vt
    rms = np.sqrt((pad_.reshape(nb, blk) ** 2).mean(1))
    envb = np.zeros(nb); acc = 0.0
    for i, x in enumerate(rms):
        acc += (.6 if x > acc else .03) * (x - acc); envb[i] = acc
    env = np.repeat(envb, blk)[:N]
    talk = np.clip(env / (np.percentile(env[i0:i0 + len(v)], 75) + 1e-9), 0, 1)
    base = 10 ** (-10.5 / 20)                  # music level under speech: clearly audible, ~16 dB under the voice
    gain = base * (1 - .3 * talk)            # dips gently while words are spoken
    # louder on cover and end card
    t = np.arange(N) / SR
    lift = np.clip(1 - (t - TL["cover"]) / .4, 0, 1) + np.clip((t - TL["videoEnd"] + .2) / .4, 0, 1)
    gain *= 1 + 1.5 * np.clip(lift, 0, 1)
    fade = np.clip(t / .25, 0, 1) * np.clip((dur - t) / .6, 0, 1)
    mix = m * (gain * fade)[:, None]

    # sfx
    place(mix, whoosh(.6, True), TL["cover"] - .45, .16)          # cover -> video
    place(mix, chime(1318.5), .05, .05)                            # hook accent
    for k, (s, e_) in TL["cues"].items():
        if k != "viral": place(mix, whoosh(.45, True), s - .12, .05)
    place(mix, whoosh(.6, False), TL["videoEnd"] - .2, .12)        # into end card
    place(mix, chime(1760, 1.0), TL["videoEnd"] + .1, .06)

    k = 10 ** (-2.8 / 20)
    write_wav(os.path.join(B, "stem_music.wav"), (mix * k).astype(np.float32))
    write_wav(os.path.join(B, "stem_voice.wav"), (vt * k).astype(np.float32))
    out = (mix + vt[:, None]) * k   # ~ -14 LUFS stereo
    pk = np.abs(out).max()
    if pk > .98: out *= .98 / pk
    write_wav(os.path.join(B, "mix.wav"), out.astype(np.float32))
    print("wrote build/mix.wav", dur)


if __name__ == "__main__":
    main()
