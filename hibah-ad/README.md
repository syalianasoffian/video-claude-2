# Hibah Sejuta — Meta Ads creative (9:16, 31 s) — DRAFT 1

Text-led premium motion-graphics ad over the client's scenic river/mosque footage
(1080×1920, 30 fps, HDR HLG → SDR Rec.709 with a warm cinematic tonemap).

All text and graphics stay inside the TikTok / Reels safe zone:
220 px from top, 480 px from bottom, 120 px from left/right (bottom-right button column avoided).
Render with `--guides` to overlay the zones.

## Storyboard
| Time | Scene |
|---|---|
| 0.0–3.4 | Hook: **BIJAK** (gold serif slam) / CLIENT / SAYA NI + gold light sweep |
| 3.4–7.4 | Seorang **Doktor** – Usia 32 tahun (count-up) |
| 7.4–12.0 | Ambil Hibah **SEJUTA** – RM1,000,000 – dengan caruman **RM130** sebulan |
| 12.0–15.6 | Apa-apa terjadi, isterinya (surirumah) boleh selesaikan **SEMUA HUTANG** (house/car/loan icons ticked) |
| 15.6–18.6 | dan cover komitmen dia untuk tempoh hingga **10 TAHUN** (timeline fills) |
| 18.6–26.6 | Manfaat: Meninggal Dunia (Penyakit / Kemalangan) RM1,000,000 · Hilang Upaya Kekal RM1,000,000 · Meninggal dunia ketika menunaikan Haji / Umrah RM2,000,000 · Tambahan Bonus RM50,000 |
| 26.6–31.0 | CTA: Klik button **WHATSAPP** untuk Quotation **PERCUMA** + arrows to the ad button |

## Build
```
npm install
# background frames (tonemapped, retimed 45.3 s → 31 s)
ffmpeg -i source.mov -an -vf "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,eq=contrast=1.06:saturation=1.1,setpts=PTS*31/45.285,fps=30,scale=1080:1920:flags=lanczos" -t 31 -q:v 3 build/bg/%04d.jpg
python3 audio.py && ffmpeg -i build/mix_raw.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 build/mix.wav
node render.js --bg build/bg            # --stills 1.8,10.9 [--guides] for previews
ffmpeg -i build/video_noaudio.mp4 -i build/mix.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output.mp4
```
