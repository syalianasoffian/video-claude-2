# Takaful "Stone Concept" — 3D motion graphics

Re-edit of the original Takaful explainer into a ~29 s futuristic 3D motion-graphics video
(original aspect ratio 640×434, rendered at 1280×868). The original voice-over is kept; only
the key lines are cut together.

Pipeline:
1. `python3 src/timeline.py` – edit list of voice clips + subtitle words → `build/timeline.json`
2. `python3 src/audio.py` – voice clips + synthesized SFX + ambient bed → `build/mix.wav`
   (needs the original at `build/original.mp4`)
3. `node src/render.js` – renders `src/index.html` (Three.js) frame by frame in headless Chromium → `build/video_noaudio.mp4`
   (`--stills 1,5,9` for preview frames)
4. Mux: `ffmpeg -i build/video_noaudio.mp4 -i build/mix.wav -c:v copy -c:a aac output/takaful.mp4`

---

# MLTT "Plan B" — talking-head + motion graphics (9:16) — `src2/`

Hybrid edit of the 40 s talking-head clip: pauses removed, punch-in zooms, person segmentation
for a 2.5D look (graphics behind and in front of the speaker), navy/gold/white panels, word-by-word
Malay subtitles, 1 s hook cover, 1 s follow end card, watermark, cleaned voice + soft music.
All text stays in the TikTok/Reels safe zone (x 120–960, y 220–1440).

Pipeline (source at `build2/original.mov`, selfie model at `build2/selfie.tflite`):
1. Transcribe (faster-whisper `medium`, Malay) → `build2/words.json`
2. `python3 src2/edit.py build2/voice16.wav build2/words.json build2/edl.json` – pause cuts + remapped words
3. `node src2/render_gfx.js build2/edl.json build2/gfx` – overlay layers (`src2/gfx.html`)
4. `python3 src2/audio.py build2/edl.json build2/mix.wav` – voice clean-up, music, ducking
5. `python3 src2/composite.py build2/edl.json build2/gfx build2/video_noaudio.mp4`
6. `ffmpeg -i build2/video_noaudio.mp4 -i build2/mix.wav -c:v copy -c:a aac -b:a 192k -shortest output/mltt_planb_draft.mp4`
