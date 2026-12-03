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

# Medical card tips — 9:16 animated infographic (`infographic/`)

Vertical (1080×1920) navy/white/gold explainer built on the full original narration
(`build/narration.m4a`, 51.8 s, timing kept unedited), preceded by a 1.5 s cover (total 54.1 s). Instagram/TikTok handle watermark runs the whole video at the bottom of the safe zone. All graphics and subtitles sit inside the
TikTok / Reels safe zone (220 px top, 480 px bottom, 120 px sides) and clear the right-hand button rail
(content column ≈ x 130–915).

Scenes: hook (two quotations RM100 vs RM180) → problem ("JANGAN!", murah ≠ berbaloi) →
4-point checklist (annual limit bars, contribution-vs-age line chart, Hibah/TPD/waiver icons,
no-claim-bonus flow) → number counters (RM160, RM1.5 juta, RM1,000) → takeaway + CTA.

Pipeline:
1. Word timings: transcribe the narration with faster-whisper (large-v3, `language="ms"`, word timestamps) → `build/words.json`
2. `python3 infographic/timeline.py` – subtitle pages, number tokens → `build/info_timeline.json`
3. `python3 infographic/audio.py` – levelled narration (quiet words lifted) + ducked music bed, room tone and soft SFX at -14 LUFS → `build/info_mix.wav`
4. `node infographic/render.js` → `build/info_noaudio.mp4` (`--stills 1,9.3 --guides` for preview frames with safe-zone overlay)
5. `ffmpeg -i build/info_noaudio.mp4 -i build/info_mix.wav -c:v copy -c:a aac -shortest output/takaful_infographic_draft2.mp4`
