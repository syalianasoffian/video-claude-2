"""Family Day 2026 reel — draft edit.

python3 build.py RAW_DIR WORK_DIR OUT.mp4
RAW_DIR holds clip1.mp4 ... clip6.mp4 (portrait iPhone footage).
WORK_DIR must already contain titles/*.png (titles.py) and music.wav (music.py).
Music is 96 BPM, so one bar = 2.5 s; every cut lands on a bar line.
"""
import json
import os
import subprocess
import sys

RAW, WORK, OUT = sys.argv[1:4]
FPS = 30
SEG = os.path.join(WORK, "seg")
os.makedirs(SEG, exist_ok=True)

# (clip, source_start, speed, cut_in_time, transition_into_this, note)
#   speed < 1 = slow motion. Timeline length = next cut - this cut.
EDIT = [
    ("clip2", 13.0, 0.80, 0.0, None, "pool courtyard - opening title"),
    ("clip1", 0.0, 1.00, 5.0, ("fade", 0.6), "arrival through the glass door"),
    ("clip1", 2.2, 1.00, 7.5, ("fade", 0.5), "kids on the sofa (original audio)"),
    ("clip1", 13.0, 0.80, 10.0, ("fade", 0.5), "courtyard garden"),
    # ---- beat drop at 15 s: upbeat section, cuts on every bar
    ("clip2", 0.5, 1.00, 15.0, ("fadewhite", 0.4), "kitchen"),
    ("clip2", 4.0, 1.00, 17.5, ("fade", 0.25), "kitchen island"),
    ("clip1", 19.0, 1.00, 20.0, ("smoothleft", 0.35), "dining table"),
    ("clip2", 7.0, 1.00, 22.5, ("fade", 0.25), "counter by the pool"),
    ("clip2", 9.5, 1.00, 25.0, ("fade", 0.25), "pool reveal"),
    ("clip4", 0.0, 1.00, 27.5, ("smoothup", 0.35), "stairs & lounge chairs"),
    ("clip4", 3.5, 1.00, 30.0, ("fade", 0.25), "room door"),
    ("clip4", 8.0, 1.00, 32.5, ("fade", 0.25), "room view"),
    ("clip6", 0.0, 1.00, 35.0, ("smoothleft", 0.35), "bedroom"),
    ("clip6", 5.5, 1.00, 37.5, ("fade", 0.25), "loft"),
    ("clip4", 12.5, 1.00, 40.0, ("fade", 0.25), "looking up the stairwell"),
    ("clip1", 19.9, 0.75, 42.5, ("fade", 0.25), "staircase"),
    ("clip1", 4.7, 0.55, 45.0, ("fade", 0.4), "kids - slow motion"),
    # ---- outro at 50 s
    ("clip6", 14.0, 0.80, 50.0, ("fade", 0.7), "brick wall & window"),
    ("clip2", 17.4, 0.42, 55.0, ("fade", 0.8), "pool - ending titles"),
]
TOTAL = 65.0

# (png, start, end, fade)
TEXT = [
    ("title", 0.6, 4.7, 0.6),
    ("cap1", 7.8, 12.2, 0.5),
    ("cap2", 17.8, 22.2, 0.4),
    ("cap3", 35.3, 39.7, 0.4),
    ("cap4", 45.4, 49.6, 0.5),
    ("ending", 56.0, 64.0, 0.9),
]

# warm cinematic grade on the HLG footage decoded as-is (no tonemap: keeps skin tones natural)
GRADE = (
    "eq=contrast=1.07:brightness=0.01:saturation=1.10:gamma=0.98,"
    "colorbalance=rs=0.02:bs=-0.03:rm=0.035:gm=0.005:bm=-0.035:rh=0.02:bh=-0.03,"
    "unsharp=5:5:0.55:5:5:0,vignette=angle=PI/5:mode=forward"
)


def run(cmd):
    subprocess.run(cmd, check=True)


def render_segment(i, clip, ss, speed, t_in, t_out, d_in, d_out):
    """Render one shot as an exact-length 1080x1920 intermediate, stabilised and graded."""
    length = (t_out - t_in) + d_in / 2 + d_out / 2
    src_len = length * speed + 0.1
    src_ss = max(0.0, ss - d_in / 2 * speed)
    out = os.path.join(SEG, f"s{i:02d}.mp4")
    trf = os.path.join(SEG, f"s{i:02d}.trf")
    src = os.path.join(RAW, clip + ".mp4")
    base = f"scale=1080:1920:flags=lanczos,setsar=1"
    if os.path.exists(out) and os.environ.get("REUSE"):
        return out, length
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{src_ss:.3f}", "-t", f"{src_len:.3f}", "-i", src,
         "-vf", f"{base},vidstabdetect=shakiness=5:accuracy=12:result={trf}", "-f", "null", "-"])
    vf = [base, f"vidstabtransform=input={trf}:smoothing=18:optzoom=2:zoomspeed=0.2:interpol=bicubic"]
    if speed < 0.999:
        vf.append(f"setpts=PTS/{speed}")
        if speed < 0.7:
            vf.append(f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1")
    vf += [f"fps={FPS}", GRADE, "format=yuv420p"]
    frames = round(length * FPS)
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{src_ss:.3f}", "-t", f"{src_len:.3f}", "-i", src,
         "-vf", ",".join(vf), "-an", "-frames:v", str(frames), "-c:v", "libx264", "-preset", "medium",
         "-crf", "16", "-r", str(FPS), out])
    return out, length


segs = []
for i, (clip, ss, speed, t_in, tr, note) in enumerate(EDIT):
    t_out = EDIT[i + 1][3] if i + 1 < len(EDIT) else TOTAL
    d_in = tr[1] if tr else 0.0
    d_out = EDIT[i + 1][4][1] if i + 1 < len(EDIT) else 0.0
    path, length = render_segment(i, clip, ss, speed, t_in, t_out, d_in, d_out)
    segs.append((path, length))
    print(f"[{i:02d}] {t_in:5.1f}-{t_out:5.1f}s  {clip}@{ss:>5.1f} x{speed}  {note}", flush=True)

# ---- assemble: xfade chain + title overlays + final fade
inputs, fc = [], []
for p, _ in segs:
    inputs += ["-i", p]
prev = "[0:v]"
for i in range(1, len(segs)):
    kind, d = EDIT[i][4]
    off = EDIT[i][3] - d / 2
    fc.append(f"{prev}[{i}:v]xfade=transition={kind}:duration={d}:offset={off:.3f}[x{i}]")
    prev = f"[x{i}]"
n = len(segs)
for j, (png, a, b, f) in enumerate(TEXT):
    inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{TOTAL}", "-i", os.path.join(WORK, "titles", png + ".png")]
    k = n + j
    fc.append(f"[{k}:v]format=rgba,fade=in:st={a}:d={f}:alpha=1,fade=out:st={b - f}:d={f}:alpha=1[t{j}]")
    fc.append(f"{prev}[t{j}]overlay=0:0:enable='between(t,{a},{b})'[o{j}]")
    prev = f"[o{j}]"
fc.append(f"{prev}fade=in:st=0:d=0.8,fade=out:st={TOTAL - 1.5}:d=1.5,format=yuv420p[vout]")

# ---- audio: music bed + original sound from the arrival & kids shots, music ducked under them
idx_music = n + len(TEXT)
inputs += ["-i", os.path.join(WORK, "music.wav")]
idx_a1 = idx_music + 1
inputs += ["-ss", "0.0", "-t", "5.0", "-i", os.path.join(RAW, "clip1.mp4")]  # door + kids, src 0-5 -> timeline 5-10
fc.append(f"[{idx_a1}:a:0]aresample=44100,highpass=f=90,volume=9dB,"
          f"afade=in:st=0:d=0.4,afade=out:st=4.4:d=0.6,adelay=5000|5000,apad[orig]")
fc.append(f"[{idx_music}:a]volume='if(between(t,5,10),0.45,1)':eval=frame,apad[mus]")
fc.append(f"[mus][orig]amix=inputs=2:duration=first:normalize=0,atrim=0:{TOTAL},"
          f"loudnorm=I=-14:TP=-1.5:LRA=11[aout]")

graph = ";\n".join(fc)
with open(os.path.join(WORK, "graph.txt"), "w") as fh:
    fh.write(graph)
run(["ffmpeg", "-v", "error", "-stats", "-y", *inputs, "-filter_complex_script", os.path.join(WORK, "graph.txt"),
     "-map", "[vout]", "-map", "[aout]", "-t", str(TOTAL),
     "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "high", "-pix_fmt", "yuv420p",
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
     "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-movflags", "+faststart", OUT])
print("done ->", OUT)
