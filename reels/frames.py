"""Base picture track: cover freeze-frame, the cut talking-head footage with eased
punch-in zooms (face-anchored, sub-pixel), and a blurred freeze for the ending card.
Output: build/reels/base.mp4 (1080x1920, 30 fps, no audio)."""
import json, os, subprocess, math
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build", "reels")
TL = json.load(open(os.path.join(B, "timeline.json")))
W, H, FPS = 1080, 1920, TL["fps"]
CX, CY = 590, 860                      # zoom anchor ~ chin: punch-ins push the face up, never down onto the graphics
BASE = [1.0, 1.045, 1.0, 1.05]          # alternate framing at every cut hides jump cuts

def smooth(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
def zoom(t, seg):
    z = BASE[seg % len(BASE)] + .012 * math.sin(t * .35)
    for a, b, k in TL["punch"]:
        z += k * smooth((t - a) / .32) * smooth((b - t) / .4)
    return z
def tf(img, z, cx=CX, cy=CY):
    return img.transform((W, H), Image.AFFINE, (1 / z, 0, cx - cx / z, 0, 1 / z, cy - cy / z), Image.BICUBIC)

dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", os.path.join(B, "original.mov"), "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                        "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "12",
                        "-pix_fmt", "yuv420p", os.path.join(B, "base.mp4")], stdin=subprocess.PIPE)
fsz = W * H * 3; cur_i, cur = -1, None
def src_frame(i):
    global cur_i, cur
    while cur_i < i:
        buf = dec.stdout.read(fsz)
        if len(buf) < fsz: break
        cur = Image.frombuffer("RGB", (W, H), buf); cur_i += 1
    return cur

# cover frame (needs a seek-free read: decode separately)
cov = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(TL["coverSrc"]), "-i", os.path.join(B, "original.mov"),
                      "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
cover = Image.frombuffer("RGB", (W, H), cov)
n_cover = round(TL["cover"] * FPS)
for f in range(n_cover):
    enc.stdin.write(tf(cover, 1.06 + .03 * f / n_cover).tobytes())

seq = []   # (segment index, src time) for every main frame
n_main = round(TL["main"] * FPS)
for f in range(n_main):
    tm = f / FPS; acc = 0
    for si, (a, b) in enumerate(TL["keep"]):
        if tm < acc + (b - a) or si == len(TL["keep"]) - 1:
            seq.append((si, a + tm - acc)); break
        acc += b - a
last = None
for f, (si, s) in enumerate(seq):
    t = TL["cover"] + f / FPS
    img = src_frame(round(s * FPS))
    last = tf(img, zoom(t, si)); enc.stdin.write(last.tobytes())
    if f % 300 == 0: print("frame", f, "/", n_main, flush=True)

end = ImageEnhance.Brightness(last.filter(ImageFilter.GaussianBlur(22))).enhance(.55)
n_end = round(TL["duration"] * FPS) - n_cover - n_main
for f in range(n_end):
    enc.stdin.write(tf(end, 1.02 + .02 * f / max(1, n_end)).tobytes())
enc.stdin.close(); enc.wait(); dec.kill()
print("wrote base.mp4", n_cover + n_main + n_end, "frames")
