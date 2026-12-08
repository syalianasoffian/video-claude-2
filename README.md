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

# MRTT Takaful reel (9:16) — `reels/`

Talking-head edit for TikTok / Reels / FB Ads: 1 s hook cover → cut footage with punch-in zooms,
navy/gold motion graphics, word-by-word Malay subtitles, watermark → 1 s follow/like/share ending.
All graphics stay inside the safe zone (220 px top, 480 px bottom, 120 px sides, bottom-right kept clear).

Pipeline (source clip at `build/reels/original.mov`, transcript words at `build/reels/words_raw.json`):
1. `python3 reels/edit.py` – edit list (kept ranges, subtitle pages, scene times, zooms) → `build/reels/timeline.json`
2. `python3 reels/audio.py` – cleaned/levelled voice + soft synthesized music bed (ducked) + SFX → `build/reels/mix.wav`
3. `python3 reels/frames.py` – cover freeze, cut footage with face-anchored zooms, blurred ending → `build/reels/base.mp4`
4. `node reels/render.js` – renders `reels/overlay.html` per frame and composites everything → `output/mrtt_takaful_draft.mp4` (final: `--out output/MLTT_Takaful_FINAL.mp4`)
   (`--stills 0,5,12 --guides` for preview frames with the safe-zone guide)
