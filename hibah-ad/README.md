# Hibah Sejuta — Meta Ads creative (9:16, 30 s) — FINAL

Text-led premium motion-graphics ad over the client's scenic river/mosque footage
(1080×1920, 30 fps, original colours: HLG shown SDR-compatible, only BT.2020→BT.709 primaries, no grade/filter).

All text and graphics stay inside the TikTok / Reels safe zone:
220 px from top, 480 px from bottom, 120 px from left/right (bottom-right button column avoided).
Render with `--guides` to overlay the zones.

## Storyboard
| Time | Scene |
|---|---|
| 0.0–3.0 | Hook, fully visible on frame 1: **BIJAK** / CLIENT SAYA NI / AMBIL HIBAH **SEJUTA** |
| 3.0–5.8 | Seorang **Doktor** – Usia 32 tahun |
| 5.8–9.4 | Ambil Hibah **SEJUTA** – RM1,000,000 – dengan caruman **RM130** sebulan |
| 9.4–12.2 | Apa-apa terjadi, isterinya (surirumah) boleh selesaikan **SEMUA HUTANG** |
| 12.2–14.6 | dan cover komitmen dia untuk tempoh hingga **10 TAHUN** |
| 14.6–21.4 | Manfaat: RM1,000,000 · RM1,000,000 · Haji/Umrah RM2,000,000 · Bonus RM50,000 |
| 21.4–25.0 | CTA: Klik button **WHATSAPP** untuk Quotation **PERCUMA** |

## Build
```
npm install
# background frames (tonemapped, retimed 45.3 s → 30 s)
ffmpeg -i source.mov -an -vf "zscale=tin=bt709:t=bt709:pin=bt2020:p=bt709:min=bt2020nc:m=bt709:r=tv,format=yuv420p,setpts=PTS*30/45.285,fps=30,scale=1080:1920:flags=lanczos" -t 30 -q:v 3 build/bg/%04d.jpg
python3 audio.py && ffmpeg -i build/mix_raw.wav -af loudnorm=I=-14:TP=-1.5:LRA=11 build/mix.wav
node render.js --bg build/bg            # --stills 1.8,10.9 [--guides] for previews
ffmpeg -i build/video_noaudio.mp4 -i build/mix.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart output.mp4
```

Draft 3: persistent disclaimer at the bottom of the safe zone (y 1362–1438): "*Caruman bergantung kepada umur, kesihatan & pelan yang dipilih. Tertakluk kepada terma & syarat serta proses underwriting."

Final export: `node render.js --bg build/bg --out build/final_master.mp4`, then mux with H.264 High 4.2, CRF 17 (max 16 Mbps), GOP 60, AAC 192k 48 kHz, faststart → output/hibah-sejuta-FINAL.mp4 (-14.5 LUFS). Cover: first frame → output/hibah-sejuta-FINAL-cover.png.

Final 30 s: scene timeline is authored in 25 units and played on a 1.2× slower clock (`TS` in index.html, `K` in audio.py) → output/hibah-sejuta-FINAL-30s.mp4. Storyboard times above ×1.2.

4:5 Feed version: `ffmpeg -i output/hibah-sejuta-FINAL-30s.mp4 -vf crop=1080:1350:0:150` → output/hibah-sejuta-FINAL-30s-4x5.mp4 (all text incl. kicker and disclaimer stays in frame).
