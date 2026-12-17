"""Render the text overlays as transparent 1080x1920 PNGs (Pillow), with colour emoji hearts."""
import os
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
FONTS = sys.argv[2] if len(sys.argv) > 2 else "fonts"
OUT = sys.argv[1] if len(sys.argv) > 1 else "build/titles"
os.makedirs(OUT, exist_ok=True)
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"


def font(name, size, weight=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    if weight:
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
    return f


def heart(height):
    ef = ImageFont.truetype(EMOJI, 109)
    im = Image.new("RGBA", (140, 140), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((0, 0), "\u2764\ufe0f", font=ef, embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((int(im.width * height / im.height), height), Image.LANCZOS)


def line_img(text, f, fill=(255, 255, 255, 255), tracking=0, with_heart=False):
    """Render one line (optional letter-spacing and trailing heart) to a tight RGBA image."""
    asc, desc = f.getmetrics()
    widths = [f.getlength(c) + tracking for c in text]
    w = int(sum(widths) - tracking) + 4
    hh = None
    if with_heart:
        hh = heart(int(asc * 0.72))
        w += int(asc * 0.25) + hh.width
    im = Image.new("RGBA", (w + 8, asc + desc + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 4
    for c, cw in zip(text, widths):
        d.text((x, 4), c, font=f, fill=fill)
        x += cw
    if hh is not None:
        x += int(asc * 0.25) - tracking
        im.alpha_composite(hh, (int(x), 4 + int(asc * 0.22)))
    return im


def compose(lines, center_y, gap=18, scrim=None):
    """lines: list of RGBA images, stacked & centred. Adds soft shadow + optional scrim."""
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    total = sum(l.height for l in lines) + gap * (len(lines) - 1)
    if scrim:
        s = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(s)
        pad = scrim
        sd.rectangle((0, center_y - total // 2 - pad, W, center_y + total // 2 + pad), fill=(20, 12, 6, 110))
        s = s.filter(ImageFilter.GaussianBlur(pad * 0.8))
        canvas.alpha_composite(s)
    text = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    y = center_y - total // 2
    for l in lines:
        text.alpha_composite(l, ((W - l.width) // 2, y))
        y += l.height + gap
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    a = text.getchannel("A").point(lambda v: int(v * 0.75))
    shadow.putalpha(a)
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    canvas.alpha_composite(shadow, (0, 4))
    canvas.alpha_composite(text)
    return canvas


def rule(width=220, color=(255, 236, 210, 230)):
    im = Image.new("RGBA", (width, 6), (0, 0, 0, 0))
    ImageDraw.Draw(im).line((0, 3, width, 3), fill=color, width=2)
    return im


WARM = (255, 238, 214, 255)

# Opening title
compose([
    line_img("FAMILY DAY 2026", font("PlayfairDisplay.ttf", 90, 700), with_heart=True),
    rule(),
    line_img("BT Haus, Alor Setar, Kedah".upper(), font("Montserrat.ttf", 38, 400), fill=WARM, tracking=5),
    line_img("17 \u2013 19 December 2026", font("Cormorant.ttf", 58, 500), fill=WARM),
], 900, gap=26, scrim=150).save(f"{OUT}/title.png")

captions = {
    "cap1": "Together is our favourite place to be.",
    "cap2": "Good food, great company.",
    "cap3": "Little moments, big memories.",
    "cap4": "Laughter, love & endless memories.",
}
cf = font("Cormorant.ttf", 70, 600)
for k, txt in captions.items():
    # balanced two-line wrap when too wide
    lines = [txt]
    if cf.getlength(txt) > 900:
        words = txt.split()
        best = min(range(1, len(words)), key=lambda i: abs(cf.getlength(" ".join(words[:i])) - cf.getlength(" ".join(words[i:]))))
        lines = [" ".join(words[:best]), " ".join(words[best:])]
    compose([line_img(l, cf, fill=(255, 250, 242, 255)) for l in lines], 1480, gap=4, scrim=90).save(f"{OUT}/{k}.png")

# Ending
compose([
    line_img("Until Our Next", font("PlayfairDisplay.ttf", 84, 600)),
    line_img("Family Getaway", font("PlayfairDisplay.ttf", 84, 600), with_heart=True),
    rule(),
    line_img("Family is where life begins", font("Cormorant.ttf", 60, 500), fill=WARM),
    line_img("and love never ends.", font("Cormorant.ttf", 60, 500), fill=WARM),
], 940, gap=16, scrim=170).save(f"{OUT}/ending.png")
print("titles ->", OUT)
