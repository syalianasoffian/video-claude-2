"""Frame compositor: 9:16 source -> 4:5 1080x1350 @30fps with grade, subtle skin retouch,
jump-cut / punch-in zooms anchored on the face, graphics overlay, and final mux.

usage: python3 meta_ad/compose.py [--stills 2,30,60] [--out output/file.mp4]
needs build/ad/timeline.json, build/ad/faces.json, build/ad/ovl/*.png (unless --no-ovl), build/ad/mix.wav
"""
import json, os, sys, subprocess, numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build", "ad")
tl = json.load(open(os.path.join(B, "timeline.json")))
args = sys.argv[1:]
opt = lambda k, d=None: args[args.index(k) + 1] if k in args else d
FMT = opt("--fmt", "45")       # 45 = 1080x1350 feed, 916 = 1080x1920 Reels/Stories
SUF = "916" if FMT == "916" else ""
FPS, W, H = tl["fps"], tl["w"], (1920 if FMT == "916" else tl["h"])
SW, SH = 1080, 1920
Y0 = 0 if FMT == "916" else 280   # base window inside the 9:16 source (4:5 keeps full head + shoulders)

# ---------------------------------------------------------------- face track (smoothed)
fr = [r for r in json.load(open(os.path.join(B, "faces.json"))) if r[1] is not None]
ft = np.array([r[0] for r in fr]); fx = np.array([r[1] for r in fr]); fy = np.array([r[2] for r in fr]); fw = np.array([r[3] for r in fr])
grid = np.arange(0, 84, 0.25)
def smooth(v, k=7):
    g = np.interp(grid, ft, v); ker = np.hanning(k + 2)[1:-1]; ker /= ker.sum()
    return np.convolve(np.pad(g, k, mode="edge"), ker, "same")[k:-k]
FX, FY, FW = smooth(fx), smooth(fy), smooth(fw)
face = lambda ts: (np.interp(ts, grid, FX), np.interp(ts, grid, FY), np.interp(ts, grid, FW))

# ---------------------------------------------------------------- time mapping + zoom
segs = tl["segments"]
def src_time(t):
    if t < tl["cover"]:
        return tl["hold_frame"], -1
    for i, s in enumerate(segs):
        e = s["out_in"] + s["src_out"] - s["src_in"]
        if t < e or i == len(segs) - 1:
            return min(s["src_in"] + t - s["out_in"], s["src_out"] - 1 / FPS), i
smooth01 = lambda x: (lambda c: c * c * (3 - 2 * c))(min(max(x, 0), 1))
def zoom(t, seg):
    if seg < 0:                                   # cover: slow push
        return 1.03 + 0.03 * t / tl["cover"]
    z = 1.0 if seg % 2 == 0 else 1.045            # jump-cut alternation
    for p in tl["punch"]:
        a = smooth01((t - p["s"]) / 0.22) * (1 - smooth01((t - p["e"]) / 0.35))
        z *= 1 + (p["z"] - 1) * a
    if t > tl["body_end"]:                        # end card: gentle push on the held smile
        z *= 1 + 0.03 * smooth01((t - tl["body_end"]) / 3)
    return z

# ---------------------------------------------------------------- look
x = np.arange(256) / 255.0
curve = np.clip(x ** 1.13, 0, 1)                 # richer midtones (face was reading pale)
curve = curve + 0.07 * np.sin(2 * np.pi * (curve - 0.5)) * -0.5 * (1 - abs(2 * curve - 1))  # gentle S
curve = 0.5 + (curve - 0.5) * 1.08 - 0.005
LUT_B = np.clip(curve * 255 * 0.955, 0, 255).astype(np.uint8)          # warmer white balance
LUT_G = np.clip(curve * 255 * 0.995, 0, 255).astype(np.uint8)
LUT_R = np.clip(curve * 255 * 1.03 + 2, 0, 255).astype(np.uint8)
LUT = np.dstack([LUT_B, LUT_G, LUT_R]).reshape(1, 256, 3)

def grade(img):
    img = cv2.LUT(img, LUT)
    f = img.astype(np.float32)
    g = f.mean(2, keepdims=True)
    f = g + (f - g) * 1.15                       # +15% saturation
    blur = cv2.GaussianBlur(f, (0, 0), 1.3)
    f = f + (f - blur) * 0.45                    # sharpen
    return np.clip(f, 0, 255).astype(np.uint8)

def retouch(img, cx, cy, fwid):
    """Subtle skin smoothing inside a feathered face ellipse, skin-coloured pixels only."""
    rx, ry = int(fwid * 0.62), int(fwid * 0.80)
    x0, y0 = max(int(cx - rx), 0), max(int(cy - ry), 0)
    x1, y1 = min(int(cx + rx), W), min(int(cy + ry), H)
    if x1 - x0 < 50 or y1 - y0 < 50:
        return img
    roi = img[y0:y1, x0:x1]
    small = cv2.resize(roi, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    sm = cv2.bilateralFilter(small, 0, 22, 5)
    sm = cv2.resize(sm, (roi.shape[1], roi.shape[0]), interpolation=cv2.INTER_LINEAR)
    ycc = cv2.cvtColor(roi, cv2.COLOR_BGR2YCrCb)
    skin = cv2.inRange(ycc, (60, 135, 85), (250, 175, 135)).astype(np.float32) / 255
    ell = np.zeros(roi.shape[:2], np.float32)
    cv2.ellipse(ell, (int(cx - x0), int(cy - y0)), (int(rx * 0.85), int(ry * 0.85)), 0, 0, 360, 1, -1)
    mask = cv2.GaussianBlur(skin * ell, (0, 0), 6)[..., None] * 0.5
    out = roi.astype(np.float32) * (1 - mask) + sm.astype(np.float32) * mask
    # healthy skin tone: a touch warmer / rosier and slightly denser on skin only
    m2 = mask * 2
    out = out * (1 - 0.04 * m2) + m2 * np.float32([-5, -1, 7])
    img = img.copy(); img[y0:y1, x0:x1] = out.astype(np.uint8)
    return img

def frame_out(src, ts, t, seg):
    cx, cy, cw = face(ts)
    z = zoom(t, seg)
    ax, ay = cx, cy - 0.10 * cw                  # anchor between eyes and nose
    cw_, ch_ = W / z, H / z
    x0 = ax - (ax - 0) / z; y0 = ay - (ay - Y0) / z
    x0 = min(max(x0, 0), SW - cw_); y0 = min(max(y0, 0), SH - ch_)
    M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]])
    img = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_CUBIC if z > 1.001 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    img = retouch(img, (cx - x0) * z, (cy - y0) * z, cw * z)
    return grade(img)

def composite(img, k):
    p = os.path.join(B, "ovl" + SUF, f"{k:05d}.png")
    if "--no-ovl" in args or not os.path.exists(p):
        return img
    o = cv2.imread(p, cv2.IMREAD_UNCHANGED)
    a = o[..., 3:4].astype(np.float32) / 255
    return (img.astype(np.float32) * (1 - a) + o[..., :3].astype(np.float32) * a).astype(np.uint8)

# ---------------------------------------------------------------- decode
def grab(ts):
    out = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{ts:.3f}", "-i", os.path.join(B, "original.mov"),
                          "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    return np.frombuffer(out, np.uint8).reshape(SH, SW, 3)

class Reader:
    def __init__(self):
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", os.path.join(B, "original.mov"), "-vf", f"fps={FPS}",
                                   "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, bufsize=SW * SH * 3 * 4)
        self.i, self.cur = -1, None
    def get(self, idx):
        while self.i < idx:
            buf = self.p.stdout.read(SW * SH * 3)
            if len(buf) < SW * SH * 3:
                break
            self.cur = np.frombuffer(buf, np.uint8).reshape(SH, SW, 3); self.i += 1
        return self.cur

N = int(round(tl["total"] * FPS))
stills = opt("--stills")
if stills:
    os.makedirs(os.path.join(B, "stills" + SUF), exist_ok=True)
    for s in map(float, stills.split(",")):
        k = int(round(s * FPS)); t = k / FPS; ts, seg = src_time(t)
        if t >= tl["body_end"]:
            ts = segs[-1]["src_out"] - 0.35
        img = composite(frame_out(grab(ts), ts, t, seg), k)
        cv2.imwrite(os.path.join(B, "stills" + SUF, f"c{s:06.2f}.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
    sys.exit()

out = opt("--out", os.path.join(ROOT, "output", "meta_ad_9x16_draft.mp4" if SUF else "meta_ad_4x5_draft.mp4"))
os.makedirs(os.path.dirname(out), exist_ok=True)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", os.path.join(B, "mix.wav"),
                        "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high", "-pix_fmt", "yuv420p",
                        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-r", str(FPS), "-g", str(FPS * 2), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                        "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
rd = Reader()
hold = grab(tl["hold_frame"])
last_src = segs[-1]["src_out"] - 1 / FPS
endframe = None
import time; t0 = time.time()
for k in range(N):
    t = k / FPS
    if t < tl["cover"]:
        ts, seg, src = tl["hold_frame"], -1, hold
    elif t < tl["body_end"]:
        ts, seg = src_time(t); src = rd.get(int(round(ts * FPS)))
        endframe = src
    else:
        ts, seg, src = last_src, len(segs) - 1, endframe     # freeze on her smile
    img = composite(frame_out(src, ts, t, seg), k)
    enc.stdin.write(img.tobytes())
    if k % 300 == 0:
        print(f"frame {k}/{N}  {(time.time() - t0) / (k + 1) * 1000:.0f} ms/frame", flush=True)
enc.stdin.close(); enc.wait()
print("wrote", out)
