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

# Meta Ads talking-head edit (4:5, 1080×1350, 30 fps) — `meta_ad/`

Re-edit of the medical card talking-head video into a Facebook / Instagram feed ad.
The original speech is kept word for word; only pauses are tightened.

Pipeline (source video at `build/ad/original.mov`, face track at `build/ad/faces.json`):
1. `python3 meta_ad/timeline.py` – pause cuts, Malay subtitle cues with keyword colours, punch-in zooms,
   graphics events → `build/ad/timeline.json` (transcript: `meta_ad/transcript_raw.json`)
2. `python3 meta_ad/audio.py` – voice clean-up (denoise, EQ, compression, de-ess), cuts, synthesized
   low-volume music bed, −16 LUFS → `build/ad/mix.wav`
3. `node meta_ad/render_overlay.js` – subtitles + graphics + hook cover + WhatsApp CTA as transparent PNGs
4. `python3 meta_ad/compose.py` – 4:5 reframe, grade, subtle skin smoothing, zooms, overlay, mux
   → `output/meta_ad_4x5_draft.mp4`

9:16 Reels/Stories version: `node meta_ad/render_overlay.js --fmt 916` then `python3 meta_ad/compose.py --fmt 916`
→ `output/meta_ad_9x16_draft.mp4` (full 9:16 frame, text kept inside Reels/Stories safe zones).
