"""
Builds every raster brand asset for the RNR Forwarding site.

  python assets/make_assets.py

Outputs (site root):
  logo.png            wordmark for light backgrounds
  logo-light.png      wordmark for dark backgrounds
  favicon.svg         route mark
  favicon-32.png  favicon-16.png  apple-touch-icon.png  icon-192.png  icon-512.png
  og-image.png        1200x630 social card
  img/*.webp          graded photography at two widths
"""
import os, math
from collections import Counter
from PIL import Image, ImageDraw, ImageFont, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, "src")
FONTS = os.path.join(HERE, "fonts")
IMG = os.path.join(ROOT, "img")
os.makedirs(IMG, exist_ok=True)

NAVY = (10, 19, 39)        # #0A1327  dark section / brand ink
PAPER = (246, 245, 241)    # #F6F5F1
AZURE = (99, 180, 236)     # #63B4EC  light azure for dark grounds
AMBER = (232, 163, 61)     # #E8A33D  signal accent

def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)

# ---------------------------------------------------------------- wordmark --
def build_wordmark():
    im = Image.open(os.path.join(SRC, "logo.png")) if os.path.exists(os.path.join(SRC, "logo.png")) \
        else Image.open(os.path.join(os.path.dirname(HERE), "logo-src.png"))
    im = im.convert("RGBA")

    # dominant opaque colours decide the two brand inks
    px = im.load()
    w, h = im.size
    counts = Counter()
    for y in range(0, h, 1):
        for x in range(0, w, 1):
            r, g, b, a = px[x, y]
            if a > 240:
                counts[(r // 4 * 4, g // 4 * 4, b // 4 * 4)] += 1
    cols = [c for c, n in counts.most_common(12) if n > 40]
    navy_src = max(cols, key=lambda c: counts[c]) if cols else (24, 36, 80)
    # the azure is the only ink where green sits well above red
    azure_src = max(cols, key=lambda c: c[1] - c[0]) if cols else (0, 88, 144)

    # trim to content, keep a hair of padding
    bbox = im.getbbox()
    pad = 4
    im = im.crop((max(0, bbox[0] - pad), max(0, bbox[1] - pad),
                  min(w, bbox[2] + pad), min(h, bbox[3] + pad)))
    im.save(os.path.join(ROOT, "logo.png"))

    def remap(target_navy, target_azure):
        out = im.copy()
        o = out.load()
        w2, h2 = out.size
        for y in range(h2):
            for x in range(w2):
                r, g, b, a = o[x, y]
                if a == 0:
                    continue
                d_navy = (r - navy_src[0]) ** 2 + (g - navy_src[1]) ** 2 + (b - navy_src[2]) ** 2
                d_azure = (r - azure_src[0]) ** 2 + (g - azure_src[1]) ** 2 + (b - azure_src[2]) ** 2
                t = target_navy if d_navy <= d_azure else target_azure
                o[x, y] = (t[0], t[1], t[2], a)
        return out

    light = remap((244, 243, 238), (110, 183, 236))
    light.save(os.path.join(ROOT, "logo-light.png"))
    print("wordmark", im.size, "inks", navy_src, azure_src)

# ------------------------------------------------------------------ favicon --
def route_mark(size, bg=NAVY, pad_ratio=0.0):
    """The corridor in miniature: a curve from a white origin to an amber port."""
    S = 4
    n = size * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    inset = int(n * pad_ratio)
    box = n - 2 * inset
    d.rounded_rectangle([inset, inset, inset + box - 1, inset + box - 1],
                        radius=int(box * 0.22), fill=bg)

    def pt(t):
        # quadratic bezier inside the tile
        x0, y0 = 0.26, 0.70
        x1, y1 = 0.52, 0.30
        x2, y2 = 0.74, 0.32
        x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * x1 + t * t * x2
        y = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * y1 + t * t * y2
        return inset + x * box, inset + y * box

    pts = [pt(i / 60) for i in range(61)]
    d.line(pts, fill=AZURE, width=max(2, int(box * 0.075)), joint="curve")
    ox, oy = pt(0)
    ex, ey = pt(1)
    r1 = box * 0.055
    d.ellipse([ox - r1, oy - r1, ox + r1, oy + r1], fill=(255, 255, 255))
    r2 = box * 0.075
    d.ellipse([ex - r2, ey - r2, ex + r2, ey + r2], fill=AMBER)
    return im.resize((size, size), Image.LANCZOS)

def build_icons():
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="14" fill="#0A1327"/>
  <path d="M17 45 Q33 19 47 20" fill="none" stroke="#63B4EC" stroke-width="4.8" stroke-linecap="round"/>
  <circle cx="17" cy="45" r="3.6" fill="#F6F5F1"/>
  <circle cx="47" cy="20" r="4.8" fill="#E8A33D"/>
</svg>
'''
    open(os.path.join(ROOT, "favicon.svg"), "w", encoding="utf-8").write(svg)

    route_mark(32).save(os.path.join(ROOT, "favicon-32.png"))
    route_mark(16).save(os.path.join(ROOT, "favicon-16.png"))
    # apple touch + maskable icons get padding so nothing is clipped by the OS mask
    apple = Image.new("RGBA", (180, 180), (10, 19, 39, 255))
    apple.alpha_composite(route_mark(180, bg=(10, 19, 39, 255)).resize((180, 180)))
    apple.convert("RGB").save(os.path.join(ROOT, "apple-touch-icon.png"))
    for s in (192, 512):
        big = Image.new("RGBA", (s, s), (10, 19, 39, 255))
        mark = route_mark(int(s * 0.78), bg=(10, 19, 39, 255))
        big.alpha_composite(mark, (int(s * 0.11), int(s * 0.11)))
        big.convert("RGB").save(os.path.join(ROOT, f"icon-{s}.png"))
    # .ico for legacy
    route_mark(48).save(os.path.join(ROOT, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])
    print("icons done")

# ---------------------------------------------------------------------- og --
def tracked(d, xy, text, f, fill, tracking=0):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + tracking
    return x

def build_og():
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(im)
    # hairline grid
    for x in range(0, W, 80):
        d.line([(x, 0), (x, H)], fill=(16, 26, 46), width=1)
    for y in range(0, H, 80):
        d.line([(0, y), (W, y)], fill=(16, 26, 46), width=1)

    # corridor curve, right side, clear of the type block
    pts = []
    for i in range(61):
        t = i / 60
        bx = (1 - t) ** 2 * 760 + 2 * (1 - t) * t * 1000 + t * t * 1150
        by = (1 - t) ** 2 * 560 + 2 * (1 - t) * t * 470 + t * t * 300
        pts.append((bx, by))
    d.line(pts, fill=(52, 94, 130), width=3, joint="curve")
    d.ellipse([754, 554, 766, 566], fill=(246, 245, 241))
    d.ellipse([1138, 288, 1162, 312], fill=AMBER)

    logo = Image.open(os.path.join(ROOT, "logo-light.png")).convert("RGBA")
    lh = 78
    lw = int(logo.width * lh / logo.height)
    logo = logo.resize((lw, lh), Image.LANCZOS)
    im.paste(logo, (72, 58), logo)

    tracked(d, (72, 174), "CLEARING  &  FORWARDING  ·  NAIROBI,  KENYA", font("plexmono-500.ttf", 17), AZURE, 1.4)
    d.rectangle([72, 228, 152, 232], fill=AMBER)

    d.text((70, 258), "Cleared on arrival,", font=font("archivo-700.ttf", 74), fill=(246, 245, 241))
    d.text((70, 342), "not after it.", font=font("archivo-700.ttf", 74), fill=(246, 245, 241))

    tracked(d, (72, 458), "LICENSED CUSTOMS AGENT  ·  SEA, AIR  &  TRANSIT CARGO", font("plexmono-400.ttf", 16), (166, 188, 214), 1.1)
    tracked(d, (72, 540), "RNRFORWARDINGLTD.CO.KE", font("plexmono-500.ttf", 16), (246, 245, 241), 2.2)
    im.save(os.path.join(ROOT, "og-image.png"), optimize=True)
    print("og 1200x630")

# ------------------------------------------------------------------ photos --
def grade(im, sat=0.90, con=1.05, bri=0.99):
    im = ImageEnhance.Color(im).enhance(sat)
    im = ImageEnhance.Contrast(im).enhance(con)
    im = ImageEnhance.Brightness(im).enhance(bri)
    return im

def crop_to(im, ratio, anchor=0.5):
    w, h = im.size
    target = ratio
    if w / h > target:
        nw = int(h * target)
        x = int((w - nw) * anchor)
        return im.crop((x, 0, x + nw, h))
    nh = int(w / target)
    y = int((h - nh) * anchor)
    return im.crop((0, y, w, y + nh))

PHOTOS = [
    # source,       out name,     ratio,  widths,      vertical anchor
    ("gen-port.jpg",      "port",      16 / 9, (2000, 1100), 0.5),
    ("gen-warehouse.jpg", "warehouse", 4 / 5,  (1200, 760),  0.5),
    ("gen-road.jpg",      "road",      21 / 9, (2000, 1100), 0.5),
    ("gen-aircargo.jpg",  "aircargo",  16 / 9, (2000, 1100), 0.5),
]

def build_photos():
    for src, name, ratio, widths, anchor in PHOTOS:
        path = os.path.join(SRC, src)
        if not os.path.exists(path):
            print("skip", src); continue
        im = Image.open(path).convert("RGB")
        im = grade(im)
        im = crop_to(im, ratio, anchor)
        for w in widths:
            h = int(w / ratio)
            out = im.resize((w, h), Image.LANCZOS)
            out.save(os.path.join(IMG, f"{name}-{w}.webp"), "WEBP", quality=82, method=6)
        print("photo", name, im.size)

if __name__ == "__main__":
    # the source wordmark is copied in from the client's file
    src_logo = os.path.join(HERE, "logo-src.png")
    if not os.path.exists(os.path.join(SRC, "logo.png")) and os.path.exists(src_logo):
        Image.open(src_logo).save(os.path.join(SRC, "logo.png"))
    build_wordmark()
    build_icons()
    build_og()
    build_photos()
