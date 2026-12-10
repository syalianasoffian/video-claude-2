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

# Takaful MLTT reel — 9:16 animated infographic (`reels/`)

52 s vertical (1080×1920) explainer from `reels/assets/narration.m4a`: 1 s hook cover → narration with
animated diagrams & karaoke subtitles → 1 s Follow/Like/Share card. All text/graphics stay inside the
TikTok/Reels safe zone (220 px top, 480 px bottom, 120 px sides); watermark with both handles throughout.

1. `python3 reels/audio.py` – voice clean-up (denoise, EQ, dynamic levelling, compression, −14 LUFS),
   long pauses tightened to ~0.3 s, SFX + soft piano music bed (~17 dB under the voice, ducked a further ~5 dB while speaking) → `build/reels/mix.wav`, `build/reels/timeline.json`
   (word timings come from `reels/data/transcript.json`, a Whisper transcript with spelling fixes in `audio.py`)
2. `node reels/render.js` (`--stills 0,12.5 --guides` for preview frames with the safe zone shaded)
3. `ffmpeg -i build/reels/video_noaudio.mp4 -i build/reels/mix.wav -c:v copy -c:a aac -b:a 192k -shortest output/takaful_reels_final.mp4`
