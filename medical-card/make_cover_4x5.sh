#!/bin/bash
# 4:5 feed version with a 3 s full-poster cover before the animation (total 33 s).
set -e; cd "$(dirname "$0")"
node render.js --page poster --r 4x5 --stills 29.5 && cp build/still_poster_4x5_29.50.png draft/cover_4x5.png
ffmpeg -v error -y -loop 1 -framerate 30 -t 3.3 -i draft/cover_4x5.png -i build/video_poster_4x5.mp4 -i build/mix_poster.wav \
 -filter_complex "[0:v]format=yuv420p,setsar=1,fps=30,settb=1/30[c];[1:v]setsar=1,fps=30,settb=1/30[v];[c][v]xfade=transition=fade:duration=0.3:offset=3.0[vo];[2:a]adelay=3000|3000[ao]" \
 -map "[vo]" -map "[ao]" -t 33 -c:v libx264 -crf 17 -preset medium -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart draft/MedicalCard_poster_4x5_cover.mp4
