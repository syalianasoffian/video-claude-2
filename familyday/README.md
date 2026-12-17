# Family Day 2026 — BT Haus, Alor Setar (draft reel)

Vertical 1080×1920, 65 s, 30 fps. Beat-synced to an original synthesised track (96 BPM, 1 bar = 2.5 s).

```
S=/path/to/work            # needs raw/clip*.mp4 and fonts/ (Playfair Display, Cormorant Garamond, Montserrat from google/fonts)
python3 titles.py $S/titles $S/fonts
python3 music.py  $S/music.wav 65
python3 build.py  $S/raw $S ../output/family_day_2026_draft.mp4   # REUSE=1 skips already-rendered shots
```

The edit list (shots, slow-mo, transitions) and caption timings are the `EDIT` and `TEXT` tables at the top of `build.py`.
