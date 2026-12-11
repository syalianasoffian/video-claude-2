# EPF penama reel (talking head + motion graphics)

9:16, 1080x1920, 30 fps, ~58 s: 1 s hook cover, edited talking head, 1 s follow/DM end card.
Source video goes to `build/source.mov`; the segmentation model `selfie_multiclass_256x256.tflite` to `build/`.

1. `python3 reels/timeline.py` – pause cuts, subtitles, zoom and scene cues -> `build/timeline.json`
2. `python3 reels/audio.py` – cleaned/levelled voice + soft synthesized music (ducked) + SFX -> `build/mix.wav`
3. `node reels/render_overlay.js --workers 3` – motion graphics (back|front layers) -> `build/ov/*.png`
   (`--stills 1.6,10 --guides` for previews with the safe-zone frame)
4. `python3 reels/composite.py` – tone-map, cuts, punch-ins, 2.5D compositing, encode -> `output/reel_draft.mp4`

Safe zone for all text/graphics: 220 px top, 480 px bottom, 120 px left/right.
Needs: ffmpeg (zscale), Playwright/Chromium, `pip install mediapipe opencv-python-headless numpy`, libegl1.
