# Takaful MLTT — animated infographic explainer (9:16, 1080×1920)

Narration: "Beli rumah pertama…" (MLTT Takaful, ~51 s after pause trimming) + 1 s hook cover + 1 s end card.

Safe zone respected for TikTok / IG Reels: 220 px top, 480 px bottom, 120 px left/right; subtitles kept 160 px
from the sides to clear the bottom-right buttons. Watermark (IG @syaliana_soffian · TikTok @syaliana.soffian)
sits at the bottom edge of the safe zone for the whole video.

Pipeline (source audio at `build/original.m4a`, Whisper words at `build/tr_small.json`):
1. `python3 src/make_timeline.py` – shrinks dead-air pauses, fixes spelling → `build/cuts.json`, `build/timeline.js`
2. `python3 src/audio.py` – voice enhancement (denoise, EQ, dynaudnorm to lift quiet words, compression,
   −14 LUFS) + SFX + soft ducked music bed → `build/mix.wav`, `build/meta.js`
3. `node src/render.js` – renders `src/index.html` + `src/main.js` frame by frame → `build/video_noaudio.mp4`
   (`--stills 0,5,9 --guides` for preview frames with the safe-zone box)
4. `ffmpeg -i build/video_noaudio.mp4 -i build/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest output/takaful_mltt_DRAFT.mp4`
