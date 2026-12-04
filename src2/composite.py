"""Composite the talking-head footage with the overlay layers.

Per output frame: source frame (after pause cuts) -> zoom (punch-ins) -> person
segmentation -> background toned navy + softened -> BACK graphics -> person ->
FRONT graphics.

Full render:  python3 src2/composite.py build2/edl.json build2/gfx build2/video_noaudio.mp4
Stills:       python3 src2/composite.py build2/edl.json build2/stills build2/preview --stills 0.5,3.5
"""
import json, subprocess, sys, os
import numpy as np, cv2
import mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions

FPS, W, H = 30, 1080, 1920
COVER, END = 1.0, 1.0
COVER_SRC = 17.45                    # serious expression, fits the hook
HEAD = (540.0, 800.0)                # zoom anchor (speaker's face)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "build2", "original.mov")
MODEL = os.path.join(ROOT, "build2", "selfie.tflite")

edl_path, gfx_dir, out_path = sys.argv[1:4]
stills = None
if "--stills" in sys.argv:
    stills = [float(x) for x in sys.argv[sys.argv.index("--stills") + 1].split(",")]
edl = json.load(open(edl_path))
SEGS, WORDS, DUR = edl["segments"], edl["words"], edl["duration"]
TOTAL = round((COVER + DUR + END) * FPS)
Wd = lambda i: WORDS[i][0]

# ---------------------------------------------------------------- time maps
seg_out = []
acc = 0.0
for s, e in SEGS:
    seg_out.append((acc, acc + e - s, s))
    acc += e - s

def main_to_src(m):
    for k, (o0, o1, s) in enumerate(seg_out):
        if m < o1 or k == len(seg_out) - 1:
            return s + (m - o0), k
    return SEGS[-1][1], len(SEGS) - 1

def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)

BASE = [1.00, 1.07, 1.03, 1.09]       # alternate framing on every jump cut
PUNCH = [(11, 16, .07), (29, 30, .06), (40, 42, .06), (42, 47, .10), (47, 50, .08),
         (58, 59, .05), (63, 64, .06), (71, 75, .05), (83, 86, .08), (88, 91, .05)]

def zoom_main(m):
    _, k = main_to_src(m)
    o0 = seg_out[k][0]
    z = BASE[k % len(BASE)] + 0.006 * (m - o0)            # slow push within a shot
    for a, b, amt in PUNCH:
        t0, t1 = Wd(a) - .12, (Wd(b) - .1 if b < len(WORDS) else DUR)
        if t0 - .05 <= m <= t1 + .5:
            z += amt * ease((m - t0) / .3) * (1 - ease((m - t1) / .45))
    return z

# ------------------------------------------------------------------ look
def curve_lut():
    x = np.arange(256) / 255.0
    s = x + 0.10 * np.sin(2 * np.pi * (x - 0.5)) * -0.5 * 0          # neutral base
    s = 0.5 + (x - 0.5) * 1.06                                          # gentle contrast
    s = np.clip(s, 0, 1)
    r = np.clip(s * 1.015 + 0.006, 0, 1)
    b = np.clip(s * 0.985, 0, 1)
    return [(np.clip(c, 0, 1) * 255).astype(np.uint8) for c in (b, s, r)]   # BGR
LUT = curve_lut()
NAVY_BGR = np.array([60, 30, 10], np.float32)

yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIGNETTE = 1 - 0.45 * np.clip(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H * .45) / (H * .62)) ** 2, 0, 1)
VIGNETTE = VIGNETTE[..., None]

seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
    base_options=BaseOptions(model_asset_path=MODEL), output_confidence_masks=True))

def person_mask(bgr):
    rgb = np.ascontiguousarray(bgr[:, :, ::-1])
    r = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
    m = r.confidence_masks[0].numpy_view().astype(np.float32)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)

def warp(img, z, interp=cv2.INTER_LINEAR):
    hx, hy = HEAD
    M = np.float32([[z, 0, hx - z * hx], [0, z, hy - z * hy]])
    return cv2.warpAffine(img, M, (W, H), flags=interp, borderMode=cv2.BORDER_REFLECT)

def compose(frame, mask, z, layers, bg_dim=0.70, bg_blur=3.0, tint=0.22):
    f = warp(frame, z, cv2.INTER_CUBIC)
    m = warp(mask, z)
    m = cv2.GaussianBlur(m, (0, 0), 2.0)
    m = np.clip((m - 0.25) / 0.6, 0, 1)[..., None]
    graded = cv2.merge([cv2.LUT(f[:, :, i], LUT[i]) for i in range(3)]).astype(np.float32)
    small = cv2.resize(graded, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), bg_blur)
    bg = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
    bg = (bg * bg_dim * (1 - tint) + NAVY_BGR * tint) * VIGNETTE
    out = bg
    back, front = layers
    if back is not None:
        a = back[:, :, 3:4].astype(np.float32) / 255
        out = out * (1 - a) + back[:, :, :3].astype(np.float32) * a
    out = out * (1 - m) + graded * m
    if front is not None:
        a = front[:, :, 3:4].astype(np.float32) / 255
        out = out * (1 - a) + front[:, :, :3].astype(np.float32) * a
    return np.clip(out, 0, 255).astype(np.uint8)

def load_layers(path):
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        return None, None
    return img[:H], img[H:2 * H]

def read_frame_at(t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", SRC, "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()

def plan(i):
    """-> (kind, src_time, zoom, extra) for output frame i"""
    t = i / FPS
    if t < COVER:
        return "cover", COVER_SRC, 1.10 + 0.03 * t
    m = t - COVER
    if m >= DUR:
        return "end", None, None
    s, _ = main_to_src(m)
    return "main", s, zoom_main(m)

# ------------------------------------------------------------------ stills
if stills:
    os.makedirs(out_path, exist_ok=True)
    for t in stills:
        kind, s, z = plan(int(round(t * FPS)))
        if kind == "end":
            s, z = SEGS[-1][1] - 0.2, zoom_main(DUR - 0.01)
        fr = read_frame_at(s)
        layers = load_layers(os.path.join(gfx_dir, f"still_{t:.2f}.png"))
        if kind == "cover":
            img = compose(fr, person_mask(fr), z, layers, bg_dim=0.55, bg_blur=5, tint=0.35)
        elif kind == "end":
            img = compose(fr, person_mask(fr), z, (None, None), bg_dim=0.6, bg_blur=8, tint=0.3)
            a = layers[1][:, :, 3:4].astype(np.float32) / 255
            img = np.clip(img * (1 - a) + layers[1][:, :, :3] * a, 0, 255).astype(np.uint8)
        else:
            img = compose(fr, person_mask(fr), z, layers)
        cv2.imwrite(os.path.join(out_path, f"p_{t:.2f}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 90])
        print("still", t, kind, round(s, 2), round(z or 0, 3))
    sys.exit(0)

# --------------------------------------------------------------- full render
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                       stdout=subprocess.PIPE, bufsize=W * H * 3 * 2)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                        "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", out_path], stdin=subprocess.PIPE)
src_idx, cur, cur_mask, ema = -1, None, None, None
last_seg = None

def frame_at(sidx):
    global src_idx, cur
    while src_idx < sidx:
        raw = dec.stdout.read(W * H * 3)
        if len(raw) < W * H * 3:
            break
        cur = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        src_idx += 1
    return cur

cover_frame = read_frame_at(COVER_SRC)
cover_mask = person_mask(cover_frame)
last_main = None
for i in range(TOTAL):
    kind, s, z = plan(i)
    layers = load_layers(os.path.join(gfx_dir, f"{i:05d}.png"))
    if kind == "cover":
        img = compose(cover_frame, cover_mask, z, layers, bg_dim=0.55, bg_blur=5, tint=0.35)
    elif kind == "main":
        sidx = int(round(s * FPS))
        fr = frame_at(sidx)
        k = main_to_src(i / FPS - COVER)[1]
        mk = person_mask(fr)
        ema = mk if (ema is None or k != last_seg) else 0.55 * mk + 0.45 * ema
        last_seg = k
        img = compose(fr, ema, z, layers)
        last_main = (fr.copy(), ema.copy(), z)
    else:
        fr, mk, z = last_main
        e = i / FPS - COVER - DUR
        img = compose(fr, mk, z + 0.04 * e, (None, None), bg_dim=0.6, bg_blur=8, tint=0.3)
        a = layers[1][:, :, 3:4].astype(np.float32) / 255
        img = np.clip(img * (1 - a) + layers[1][:, :, :3] * a, 0, 255).astype(np.uint8)
    enc.stdin.write(img.tobytes())
    if i % 100 == 0:
        print("frame", i, "/", TOTAL, kind, flush=True)
enc.stdin.close(); enc.wait(); dec.kill()
print("done", out_path)
