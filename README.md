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

## Reels: Takaful health explainer (9:16, 1080×1920)

Animated infographic over the original 45 s narration (navy / white / gold), with all text and graphics
inside the TikTok/Reels safe zone (220 px top, 480 px bottom, 120 px sides; subtitles stop at x=900 to keep clear of the buttons at bottom right).

1. Put the narration at `build/reels/narration.mp3`
2. `python3 reels/audio.py` → `build/reels/mix.wav` (narration + soft SFX)
3. `node reels/render.js` → `build/reels/video_noaudio.mp4` (`--stills 1,5 --guides` shows the safe-zone overlay)
4. `ffmpeg -i build/reels/video_noaudio.mp4 -i build/reels/mix.wav -c:v copy -af loudnorm=I=-14:TP=-1.5 -ar 48000 -ac 2 -c:a aac -b:a 256k -shortest output/takaful_reels_final.mp4`
5. Cover (1 s headline before the video, also exported as thumbnail): `node reels/render.js --cover` → `build/reels/cover.mp4` + `cover.png`, then
   `ffmpeg -i build/reels/cover.mp4 -i build/reels/final_noaudio.mp4 -i build/reels/mix.wav -filter_complex "[0:v][1:v]concat=n=2:v=1:a=0[v];[2:a]adelay=1000,apad,loudnorm=I=-14:TP=-1.5,aresample=48000[a]" -map "[v]" -map "[a]" -c:v libx264 -crf 15 -pix_fmt yuv420p -ac 2 -c:a aac -b:a 256k -t 46.6 output/takaful_reels_final_cover.mp4`
