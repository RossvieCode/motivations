"""Draws the page's one look."""
import pathlib, random, re, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
W, H = 1080, 1350


def font(name, size): return ImageFont.truetype(str(ROOT / "fonts" / "Summer.ttf"), int(size))


def wrap(text, f, width):
    out = []
    for para in text.split("\n"):
        line = ""
        for w in para.split():
            t = f"{line} {w}".strip()
            if f.getlength(t) <= width or not line: line = t
            else: out.append(line); line = w
        out.append(line)
    return out


# background and ink of the page's own look, one pair for the whole post
PAIRS = {"forest": ((22, 56, 43), (205, 216, 134)), "cobalt": ((30, 54, 160), (243, 200, 208)), "tomato": ((205, 62, 36), (255, 228, 200)), "butter": ((241, 214, 122), (104, 26, 22)),
         "brown": ((64, 34, 25), (240, 170, 120)), "sky": ((184, 207, 224), (22, 40, 112)), "pink": ((239, 180, 188), (122, 14, 34)), "olive": ((92, 94, 40), (242, 224, 172)), "ink": ((19, 22, 32), (232, 224, 206))}


def slide(t, last=False, post=None, shown=None, tall=False):
    """Flat colour, one typeface, the name at the foot. Nothing else. `shown` limits how many lines are visible, for reels."""
    bg, fg = PAIRS[post["pair"]]; h = 1920 if tall else H
    t = re.sub(r'"([^"]*)"', "\u201c\\1\u201d", t.replace("'", "’")); im = Image.new("RGB", (W, h), bg); d = ImageDraw.Draw(im)
    size = 86 if len(t) <= 75 else 74; f = font("summer", size); lines, w = wrap(t, f, 900), 900
    while w > 520 and len(nxt := wrap(t, f, w - 12)) == len(lines) and max(f.getlength(l) for l in nxt) <= w - 12: w -= 12; lines = nxt      # no word left alone
    y = 380 if tall else 84
    for k, l in enumerate(lines):
        if shown is None or k < shown: d.text((80, y), l, font=f, fill=fg)
        y += size * 1.1 if l else size * .55
    if last and post["style"] == "summer": d.text((80, y + size * .55), "Love, Summer", font=f, fill=fg)
    d.text((80, 1500 if tall else H - 84), "Summer Save Us", font=font("summer", 36), fill=fg, anchor="ls")
    return im, len(lines)


def pair(post, avoid=()):
    """A colour for the whole post, different from its neighbours."""
    if not post.get("pair"):
        rnd = random.Random(zlib.crc32("".join(post["slides"]).encode())); post["pair"] = rnd.choice([p for p in PAIRS if p not in avoid])
    return post["pair"]


def render(post, folder, photo=None):
    folder = pathlib.Path(folder); folder.mkdir(parents=True, exist_ok=True); pair(post)
    for old in folder.glob("*.jpg"): old.unlink()
    rng = np.random.default_rng(1)
    for i, t in enumerate(post["slides"]):
        im, _ = slide(t, i == len(post["slides"]) - 1, post)
        a = np.asarray(im, "float32") + rng.normal(size=(H, W, 1)) * 2.2          # a trace of grain, so flat colour does not band
        Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(folder / f"{i+1}.jpg", quality=92)
