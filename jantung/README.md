# Takaful — "Baru 35 tahun, takkan kena serangan jantung?" (9:16 infographic)

Pipeline (audio source `build/jantung.m4a`, transcript `build/transcript.json` from faster-whisper):
1. `python3 jantung/audio.py` — denoise, word leveller (lifts quiet words), shortens pauses, -14 LUFS,
   adds 1 s cover lead-in → `build/jantung/voice.wav`, `build/jantung/words.json`
2. `node jantung/render.js --stills 2,9,30 --guides` — preview frames with the safe-zone overlay
3. `node jantung/render.js --cover` → `output/jantung_cover.png`
4. `node jantung/render.js` → `output/jantung_draft.mp4` (1080×1920, 30 fps)

Safe zone: x 120–960, y 220–1440 (all text, graphics, subtitles and watermark sit inside it).
