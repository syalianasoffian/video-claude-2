# Hibah Takaful — animated infographic explainer (9:16)

1080×1920, 30 fps, ~100 s. Original narration kept (enhanced + long pauses tightened).

Pipeline (run from `hibah/`):
1. Put the source audio at `build/original.m4a`.
2. `python3 src/prep.py` – voice enhancement, pause trimming, word-timed `build/timeline.json`, `build/mix.wav`
   (word timestamps come from `src/transcript.json`, a Whisper transcript with word timings)
3. `node src/render.js` – renders `src/index.html` (Canvas 2D) frame by frame → `build/video_noaudio.mp4`
   (`--stills 0,5,10 --guides` for preview frames with the safe-zone box)
4. `ffmpeg -i build/video_noaudio.mp4 -i build/mix.wav -c:v copy -c:a aac -b:a 192k -shortest output/hibah_takaful_draft.mp4`

Safe zone: 220 px top, 480 px bottom, 120 px left/right. Watermark sits just below the safe zone.
