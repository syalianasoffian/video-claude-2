# Takaful hibah: animated infographic explainer (9:16)

A 1080×1920 vertical explainer built on the original Malay narration ("Suami meninggal dunia, siapakah yang layak menuntut harta pusaka…").

Pipeline (run from this folder; the original audio goes in `build/original.m4a`):
1. `python3 src/audio.py` enhances the voice (denoise, presence EQ, `speechnorm` to lift quiet words, compression,
   loudnorm), trims long pauses, adds a soft ducked pad and SFX → `build/mix.wav`, and writes
   `build/timeline.json` (subtitle words + scene cues on the final clock, including a 1.2 s cover and a 1.2 s ending card).
   `src/transcript.json` is the word-timed transcript (faster-whisper medium).
2. `node src/render.js` renders `src/index.html` frame by frame in headless Chromium → `build/video_noaudio.mp4`
   (`--stills 0.6,10` for preview PNGs, `--guides` draws the safe-zone box).
3. `ffmpeg -i build/video_noaudio.mp4 -i build/mix.wav -c:v copy -c:a aac -b:a 192k -shortest output/takaful_infographic.mp4`

Safe zone: every text/graphic sits inside x 120–960, y 220–1440 (TikTok/Reels UI). Subtitles sit at y 1228–1378 and the
watermark at y 1398–1438.
