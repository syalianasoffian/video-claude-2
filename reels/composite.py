"""Final compositor.

Source (HLG HDR) -> tone-mapped SDR -> pause cuts per EDL -> punch-in zooms ->
BACK overlay layer composited behind the speaker (person mask from MediaPipe selfie
segmentation = 2.5D depth) -> FRONT overlay layer -> cover (frame 0..1 s) and end card ->
H.264 + mixed audio.

usage: python3 reels/composite.py                 full render -> output/reel_draft.mp4
       python3 reels/composite.py --stills 1.6,10  preview stills (needs render_overlay --stills)
"""
import json, os, subprocess, sys
import numpy as np, cv2
import mediapipe as mp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "build")
TL = json.load(open(os.path.join(B, "timeline.json")))
FPS, W, H = TL["fps"], 1080, 1920
V0, V1, DUR = TL["cover"], TL["videoEnd"], TL["duration"]
FACE = (540.0, 900.0)          # zoom anchor (speaker's chin: face grows upward, away from the cards)
COVER_SRC = 1.8                # gentle smile, eyes open: used for the hook cover
TONEMAP = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
           "zscale=t=bt709:m=bt709:r=tv,format=rgb24")
SRC = os.path.join(B, "source.mov")


def smooth(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)


def seg_index(t):
    for i, s in enumerate(TL["segments"]):
        if s["out"][0] - 1e-6 <= t < s["out"][1] - 1e-6:
            return i
    return len(TL["segments"]) - 1


def zoom(t):
    i = seg_index(t)
    z = 1.0 if i % 2 == 0 else 1.055          # alternate framing at every jump cut
    for a, b, amt in TL["zoom"]:
        z += amt * smooth((t - a + .2) / .45) * (1 - smooth((t - b) / .55))
    return z


def src_time(t):
    s = TL["segments"][seg_index(t)]
    return s["src"][0] + (t - s["out"][0])


def warp(img, z, interp=cv2.INTER_CUBIC):
    cx, cy = FACE
    M = np.float32([[z, 0, (1 - z) * cx], [0, z, (1 - z) * cy]])
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=interp, borderMode=cv2.BORDER_REFLECT)


class Segmenter:
    def __init__(self, video=True):
        o = mp.tasks.vision
        opts = o.ImageSegmenterOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=os.path.join(B, "selfie_multiclass_256x256.tflite")),
            running_mode=o.RunningMode.VIDEO if video else o.RunningMode.IMAGE,
            output_confidence_masks=True, output_category_mask=False)
        self.s = o.ImageSegmenter.create_from_options(opts); self.video = video; self.prev = None

    def __call__(self, rgb, ts_ms=0):
        small = cv2.resize(rgb, (288, 512), interpolation=cv2.INTER_AREA)
        img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(small))
        r = self.s.segment_for_video(img, int(ts_ms)) if self.video else self.s.segment(img)
        m = 1 - r.confidence_masks[0].numpy_view()          # 1 - background
        m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)
        m = np.clip((m - .35) / .3, 0, 1)                     # tighten edge
        m = cv2.GaussianBlur(m, (0, 0), 3)
        if self.video and self.prev is not None:
            m = .65 * m + .35 * self.prev                     # temporal smoothing
        self.prev = m
        return m.astype(np.float32)


def load_ov(path):
    ov = cv2.imread(path, cv2.IMREAD_UNCHANGED)              # BGRA, 2160x1920
    ov = cv2.cvtColor(ov, cv2.COLOR_BGRA2RGBA).astype(np.float32) / 255
    return ov[:, :W], ov[:, W:]


def over(base, layer, alpha):
    a = alpha[..., None]
    return base * (1 - a) + layer * a


def compose(frame, back, front, mask):
    f = frame.astype(np.float32) / 255
    if back[..., 3].max() > 0:
        f = over(f, back[..., :3], back[..., 3] * (1 - mask))
    f = over(f, front[..., :3], front[..., 3])
    return (np.clip(f, 0, 1) * 255 + .5).astype(np.uint8)


def grade(rgb):
    """gentle clean-up of the tone-mapped image: a touch of contrast and warmth"""
    f = rgb.astype(np.float32) / 255
    f = np.clip((f - .5) * 1.06 + .5 + .01, 0, 1)
    f[..., 0] *= 1.015; f[..., 2] *= .985
    return (np.clip(f, 0, 1) * 255 + .5).astype(np.uint8)


def grab(t):
    out = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", SRC, "-frames:v", "1", "-vf", TONEMAP,
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return grade(np.frombuffer(out, np.uint8).reshape(H, W, 3))


def cover_frame(t, still):
    z = 1.06 + .05 * (t / V0)
    return warp(still, z)


def end_frame(t, last):
    k = (t - V1) / max(1e-6, DUR - V1)
    f = warp(last, 1.0 + .04 * k)
    return cv2.GaussianBlur(f, (0, 0), 18)


def stills(ts):
    seg = Segmenter(video=False)
    cover = grab(COVER_SRC); last = grab(TL["segments"][-1]["src"][1] - .05)
    for t in ts:
        ov = os.path.join(B, "stills", f"ov_{t:.2f}.png")
        back, front = load_ov(ov)
        if t < V0: fr, m = cover_frame(t, cover), np.zeros((H, W), np.float32)
        elif t >= V1: fr, m = end_frame(t, last), np.zeros((H, W), np.float32)
        else:
            fr = warp(grab(src_time(t)), zoom(t)); m = seg(fr)
        out = compose(fr, back, front, m)
        cv2.imwrite(os.path.join(B, "stills", f"comp_{t:.2f}.jpg"), cv2.cvtColor(out, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 90])
        print("still", t, "zoom", round(zoom(t), 3) if V0 <= t < V1 else "-")


def full(out_path):
    n = round(DUR * FPS)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-vf", TONEMAP, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           stdout=subprocess.PIPE, bufsize=W * H * 3 * 4)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-i", os.path.join(B, "mix.wav"),
                            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out_path], stdin=subprocess.PIPE)
    seg = Segmenter(video=True)
    cover = grab(COVER_SRC)
    src_i, cur, last = -1, None, None
    zero = np.zeros((H, W), np.float32)
    for f in range(n):
        t = f / FPS
        back, front = load_ov(os.path.join(B, "ov", f"{f:05d}.png"))
        if t < V0:
            fr, m = cover_frame(t, cover), zero
        elif t >= V1:
            fr, m = end_frame(t, last), zero
        else:
            want = round(src_time(t) * FPS)
            while src_i < want:
                buf = dec.stdout.read(W * H * 3)
                if len(buf) < W * H * 3: break
                cur = np.frombuffer(buf, np.uint8).reshape(H, W, 3); src_i += 1
            fr = warp(grade(cur), zoom(t))
            m = seg(fr, t * 1000); last = fr
        enc.stdin.write(compose(fr, back, front, m).tobytes())
        if f % 60 == 0: print(f"{f}/{n}", flush=True)
    enc.stdin.close(); enc.wait(); dec.kill()
    print("wrote", out_path)


if __name__ == "__main__":
    if "--stills" in sys.argv:
        stills([float(x) for x in sys.argv[sys.argv.index("--stills") + 1].split(",")])
    else:
        os.makedirs(os.path.join(ROOT, "output"), exist_ok=True)
        full(sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(ROOT, "output", "reel_draft.mp4"))
