"""Draws the 14 looks. Textures are generated from a seed, so no two posts share the same paper or wall."""
import pathlib, random, re, zlib
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

ROOT = pathlib.Path(__file__).resolve().parent.parent
W, H = 1080, 1350
F = {"type": "Typewriter", "pixel": "Pixel", "pixelbold": "PixelBold", "book": "Book", "marker": "Marker2",
     "hand": "Hand", "stamp": "Stamp", "cond": "Condensed", "ital": "SansItalic", "summer": "Summer"}


def font(name, size, weight=None):
    f = ImageFont.truetype(str(ROOT / "fonts" / f"{F[name]}.ttf"), int(size))
    if weight:
        f.set_variation_by_axes([weight if b"eight" in a["name"] else a["default"] for a in f.get_variation_axes()])
    return f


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


def fit(text, name, width, height, big, small, lead=1.2, weight=None):
    for size in range(big, small - 1, -2):
        f = font(name, size, weight); lines = wrap(text, f, width)
        if len(lines) * size * lead <= height and max(f.getlength(l) for l in lines) <= width: break
    # balance the lines, so no short word is left alone
    w = width
    while w > width * .5 and len(nxt := wrap(text, f, w - 12)) == len(lines) and max(f.getlength(l) for l in nxt) <= w - 12:
        w -= 12; lines = nxt
    return f, lines, size, size * lead


def noise(rng, scale, w=None, h=None):
    w, h = w or W, h or H
    a = rng.normal(size=(max(2, int(h / scale) + 2), max(2, int(w / scale) + 2)))
    im = Image.fromarray(a.astype("float32")).resize((w, h), Image.BICUBIC)
    a = np.asarray(im); return (a - a.mean()) / (a.std() + 1e-6)


def surface(rng, color, scales, depth, shade=0.18, grain=0.02):
    """A lit rough surface: paper, plaster or concrete."""
    hgt = sum(noise(rng, s) * k for s, k in scales)
    light = hgt - np.roll(hgt, (2, 2), (0, 1)); light /= light.std()
    y, x = np.mgrid[0:H, 0:W]; ang = rng.uniform(-.6, .6)
    fall = ((y / H - .5) * np.cos(ang) + (x / W - .5) * np.sin(ang)) * -shade * 2
    v = 1 + light * depth + fall + noise(rng, 260) * .025 + rng.normal(size=(H, W)) * grain
    return Image.fromarray(np.clip(np.array(color)[None, None] * v[..., None], 0, 255).astype("uint8"))


def ink(im, mask, color, rng, wear=.35, soft=.8):
    """Presses ink into the surface: rough edges, thin patches, texture still visible."""
    m = np.asarray(mask.filter(ImageFilter.GaussianBlur(soft)), "float32") / 255
    m = np.clip((m + noise(rng, 2.2) * .13 - .38) * 4, 0, 1) * np.clip(1 - wear * np.clip(noise(rng, 7) - .4, 0, 1.6), 0, 1)
    b = np.asarray(im, "float32"); lum = b.mean(2, keepdims=True); lum = lum / lum.mean()
    out = b * (1 - m[..., None] * .94) + np.array(color) * lum * m[..., None] * .94
    return Image.fromarray(np.clip(out, 0, 255).astype("uint8"))


def partial(lines, n):
    out = []
    for l in lines:
        if n <= 0 and out: break
        out.append(l[:max(0, n)]); n -= len(l) + 1
    return out


def mask():
    m = Image.new("L", (W, H), 0); return m, ImageDraw.Draw(m)


def grain(im, rng, amount=10, vignette=.35):
    a = np.asarray(im, "float32") + (rng.normal(size=(H, W, 1)) * amount)
    y, x = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]
    return Image.fromarray(np.clip(a * (1 - vignette * np.clip((x**2 + y**2) / 2, 0, 1))[..., None], 0, 255).astype("uint8"))


def crop_photo(photo, i, n, rnd):
    """Moves the frame a little on every slide, like a held shot."""
    im = ImageOps.exif_transpose(photo).convert("RGB")
    z = 1 + .16 * i; bw = min(im.width, im.height * W / H) / z; bh = bw * H / W
    x = (im.width - bw) * (.5 + .25 * (i / max(1, n - 1) - .5)); y = (im.height - bh) * .55
    return im.resize((W, H), Image.LANCZOS, box=(x, y, x + bw, y + bh))


def crt(t, i, n, rng, rnd, post, photo):
    base = rnd.choice([(96, 12, 14), (70, 8, 18), (28, 20, 60), (12, 48, 40)]) if i == 0 or "_c" not in post else post["_c"]
    post["_c"] = base
    im = surface(rng, base, [(90, 1), (3, .15)], .10, .12, .10)
    f, lines, size, lh = fit(t.upper(), "pixelbold", 900, 800, 190, 70, 1.12, 500)
    m, d = mask(); y = (H - len(lines) * lh) / 2
    for l in lines: d.text((W / 2, y), l, font=f, fill=255, anchor="ma"); y += lh
    small = m.resize((W // 5, H // 5), Image.BOX).resize((W, H), Image.NEAREST)
    a = np.asarray(im, "float32")
    for blur, k, c, dx in [(42, .9, (255, 90, 40), 0), (12, .5, (255, 180, 60), 0), (0, .9, (255, 40, 120), -5), (0, .9, (120, 255, 90), 5), (0, 1.0, (255, 246, 200), 0)]:
        s = np.asarray(ImageChops.offset(small, dx, 0).filter(ImageFilter.GaussianBlur(blur)), "float32") / 255
        a = a * (1 - s[..., None] * k * (.5 if blur else .85)) + np.array(c) * s[..., None] * k * (.6 if blur else .85)
    a[::4] *= .55; a[1::4] *= .8; a[:, ::3] *= .92
    return grain(Image.fromarray(np.clip(a, 0, 255).astype("uint8")), rng, 7, .6)


def highlight(t, i, n, rng, rnd, post, photo):
    im = surface(rng, rnd.choice([(196, 188, 176), (214, 200, 170), (188, 186, 186)]), [(9, 1), (4, .5), (22, .7)], .055, .22)
    x = rnd.choice([120, 200, 260]); f, lines, size, lh = fit(t, "book", W - x - 110, 640, 76, 46, 1.5, 500)
    y0 = rnd.randint(300, max(301, int(1130 - len(lines) * lh))); hl = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(hl)
    col = rnd.choice([(236, 226, 60), (206, 236, 70), (250, 190, 70)])
    m, md = mask()
    for k, l in enumerate(lines):
        y = y0 + k * lh; w = f.getlength(l); j = lambda: rnd.randint(-5, 5)
        if l: d.polygon([(x - 16 + j(), y - 6 + j()), (x + w + 16 + j(), y - 4 + j()), (x + w + 14 + j(), y + size * 1.2 + j()), (x - 14 + j(), y + size * 1.22 + j())], fill=col)
        md.text((x, y), l, font=f, fill=255)
    im = ImageChops.multiply(im, hl.filter(ImageFilter.GaussianBlur(1.6)))
    return grain(ink(im, m, (24, 20, 18), rng, .15, .7), rng, 4, .25)


def dictionary(t, i, n, rng, rnd, post, photo):
    word, _, sub = t.partition("\n")
    big = Image.new("L", (W * 2, H * 2), 0); d = ImageDraw.Draw(big); cx, cy = W, H
    size = 330
    while font("type", size).getlength(word) > 1000: size -= 6
    f = font("type", size); d.text((cx, cy - 40), word, font=f, fill=255, anchor="mm")
    f2, lines, s2, lh = fit(sub, "type", 850, 330, 66, 44, 1.3)
    for k, l in enumerate(lines): d.text((cx - 430, cy + size * .45 + 70 + k * lh), l, font=f2, fill=255)
    ghost = Image.new("L", big.size, 0); g = ImageDraw.Draw(ghost); fg = font("type", 84)
    lore = "see also: silence, supper, stairs, door, sorry, nothing, fine, later, enough, "
    for k, yy in enumerate(range(cy - 900, cy - int(size * .8), 130)): g.text((cx - 1000 - 170 * (k % 3), yy), lore * 3, font=fg, fill=255)
    for k, yy in enumerate(range(int(cy + size * .45 + 130 + len(lines) * lh), cy + 1000, 130)): g.text((cx - 900 - 140 * (k % 3), yy), lore * 3, font=fg, fill=255)
    strip = Image.new("L", big.size, 0); sd = ImageDraw.Draw(strip); top, bot = cy - 40 - size * .55, cy - 40 + size * .5
    up = [(x, top + rnd.randint(-13, 13)) for x in range(0, W * 2 + 1, 24)]; dn = [(x, bot + rnd.randint(-13, 13)) for x in range(W * 2, -1, -24)]
    sd.polygon(up + dn, fill=255)
    ang = rnd.choice([7, 9, -6]); cut = lambda m: m.rotate(ang, Image.BICUBIC).crop((W // 2, H // 2, W // 2 + W, H // 2 + H))
    paper = surface(rng, (112, 110, 108) if i == 0 else (206, 200, 188), [(4, 1), (14, .6)], .07, .2, .05)
    red = surface(rng, rnd.choice([(118, 44, 40), (150, 96, 40)]) if i == 0 else (216, 176, 84), [(4, 1), (12, .5)], .08, .1, .05)
    sm = cut(strip); shadow = ImageChops.offset(sm, 6, 12).filter(ImageFilter.GaussianBlur(9))
    paper = Image.composite(ImageEnhance.Brightness(paper).enhance(.55), paper, shadow)
    im = Image.composite(red, paper, sm)
    im = Image.composite(ink(im, cut(ghost), (18, 16, 16), rng, .6, 3.2), im, Image.new("L", (W, H), 80))
    return grain(ink(im, cut(big), (10, 8, 8), rng, .3, 1.1), rng, 8, .5)


def message(t, i, n, rng, rnd, post, photo):
    full, t = t, t[:post.get('_shown', len(t))]
    gw, gh = 216, 270; s = Image.new("L", (gw, gh), 0); d = ImageDraw.Draw(s); d.fontmode = "1"
    f, fb = font("pixel", 16 * 2), font("pixel", 16)
    d.rectangle([10, 10, 62, 28], fill=255); d.text((14, 11), f"{160 - 23 * i - len(t)}", font=fb, fill=0)
    d.text((70, 11), f"{i+1}/{n}", font=fb, fill=255); d.line([10, 33, 205, 33], fill=255)
    d.text((10, 36), f"To: {post.get('to', 'nobody')[:14]}", font=fb, fill=255); d.line([10, 55, 205, 55], fill=255)
    if len(wrap(full, f, 194)) > 6: f = font("pixel", 24)
    lines = partial(wrap(full, f, 194), len(t))
    step = 27 if f.size == 32 else 21
    for k, l in enumerate(lines): d.text((10, 60 + k * step), l, font=f, fill=255)
    x = 10 + f.getlength(lines[-1]) + 3; y = 60 + (len(lines) - 1) * step
    if i == n - 1 or '_shown' in post: d.rectangle([x, y + 6, x + 2, y + step - 2], fill=255)
    d.line([10, 244, 205, 244], fill=255); d.text((10, 248), "Options", font=fb, fill=255); d.text((206, 248), "Not sent" if i == n - 1 else "Clear", font=fb, fill=255, anchor="ra")
    m = s.resize((W, H), Image.NEAREST); a = np.ones((H, W), "float32"); a[::5] *= .86; a[:, ::5] *= .86
    lcd = post.setdefault("_lcd", rnd.choice([(150, 168, 130), (168, 170, 164), (120, 150, 168)])); on = np.asarray(m, "float32")[..., None] / 255
    sh = np.asarray(ImageChops.offset(m, 4, 5).filter(ImageFilter.GaussianBlur(2)), "float32")[..., None] / 255
    base = np.asarray(surface(rng, lcd, [(300, 1)], .0, .22, .02), "float32")
    v = (base * (1 - .22 * sh)) * (1 - on) + np.array((26, 32, 26)) * on; v *= a[..., None]
    im = Image.fromarray(np.clip(v, 0, 255).astype("uint8"))
    ang = post.setdefault("_a", rnd.choice([-9, 8, -6])); canvas = Image.new("RGB", (W, H), (9, 9, 10))
    big = im.resize((980, 1225), Image.LANCZOS); sm = Image.new("L", big.size, 255)
    r = big.rotate(ang, Image.BICUBIC, expand=True); rm = sm.rotate(ang, Image.BICUBIC, expand=True)
    canvas.paste(r, ((W - r.width) // 2, (H - r.height) // 2), rm)
    return grain(canvas.filter(ImageFilter.GaussianBlur(.7)), rng, 9, .55)


def scrawl(text, name, box, rnd, big, small, lead, tilt=2.5, weight=None):
    f, lines, size, lh = fit(text, name, box[2], box[3], big, small, lead, weight)
    m, _ = mask(); y = box[1] + (box[3] - len(lines) * lh) / 2
    for l in lines:
        x = box[0] + rnd.randint(-8, 26)
        for ch in l:
            g = Image.new("L", (int(size * 2), int(size * 2.2)), 0)
            ImageDraw.Draw(g).text((size * .5, size * .4), ch, font=f, fill=255)
            g = g.rotate(rnd.uniform(-tilt, tilt), Image.BICUBIC)
            m.paste(255, (int(x - size * .5), int(y - size * .4 + rnd.uniform(-size, size) * .025)), g); x += f.getlength(ch)
        y += lh
    return m


def paint(t, i, n, rng, rnd, post, photo):
    im = surface(rng, (205, 198, 188), [(5, 1), (60, 1.4)], .03, .3, .02)
    y, x = np.mgrid[0:H, 0:W]; e = noise(rng, 60) * 13 + noise(rng, 14) * 3.5
    inside = np.minimum(np.minimum(x - 70, W - 80 - x), np.minimum(y - 90, H - 110 - y)) + e
    streak = np.asarray(Image.fromarray(rng.normal(size=(H, 60)).astype("float32")).resize((W, H), Image.BICUBIC))
    cov = np.clip(inside / 5, 0, 1) * np.clip(1.5 - np.clip(streak - 1.5, 0, 1) * .8, 0, 1)
    col = rnd.choice([(112, 16, 18), (140, 28, 16), (32, 34, 66)])
    red = np.asarray(surface(rng, col, [(6, .4), (3, .3)], .05, .14, .05), "float32") * (1 + streak[..., None] * .07)
    a = np.asarray(im, "float32"); im = Image.fromarray(np.clip(a * (1 - cov[..., None]) + red * cov[..., None], 0, 255).astype("uint8"))
    m = scrawl(t.upper(), "marker", (150, 200, 730, 920), rnd, 170, 70, 1.22, 4).rotate(rnd.uniform(-4, 2), Image.BICUBIC)
    return grain(ink(im, m, (244, 234, 220), rng, .22, .9), rng, 8, .55)


def stamp(t, i, n, rng, rnd, post, photo):
    im = surface(rng, rnd.choice([(196, 196, 194), (186, 178, 166), (160, 168, 172)]), [(3, .7), (14, .7), (120, 1.2)], .075, .1, .04)
    m = scrawl(t.upper(), "stamp", (100, 260, 860, 820), rnd, 150, 64, 1.25, 3)
    return grain(ink(im, m, (22, 22, 24), rng, .3, 1.1), rng, 7, .25)


def twolist(t, i, n, rng, rnd, post, photo):
    rows = [[c.strip() for c in l.split("|")] for l in t.split("\n") if "|" in l]
    im = surface(rng, rnd.choice([(92, 64, 42), (58, 66, 60)]), [(5, 1), (14, .8)], .22, .2, .06)
    page = surface(rng, (232, 230, 224), [(90, 1), (3, .1)], .022, .12, .012); m, d = mask()
    fi = font("type", 45); xs, tw = (110, 580), 400
    size = 92
    while max(font("cond", size).getlength(c.upper()) for c in rows[0]) > tw: size -= 2
    for c, x in zip(rows[0], xs): d.text((x, 190), c.upper(), font=font("cond", size), fill=255)
    d.line([110, 318, 970, 318], fill=255, width=4); y = 370
    for r in rows[1:]:
        cells = [wrap(c, fi, tw) for c in r[:2]]
        for ls, x in zip(cells, xs):
            for k, l in enumerate(ls): d.text((x, y + k * 58), l, font=fi, fill=255)
        y += max(map(len, cells)) * 58 + 72
    page = ink(page, m, (20, 20, 22), rng, .25, .6)
    page = page.crop((40, 60, 1040, 1290)).rotate(ang := rnd.uniform(-3, 3), Image.BICUBIC, expand=True)
    pm = Image.new("L", (1000, 1230), 255).rotate(ang, Image.BICUBIC, expand=True); pos = ((W - page.width) // 2, 80)
    sh = Image.new("L", (W, H), 0); sh.paste(pm, (pos[0] + 12, pos[1] + 18)); sh = sh.filter(ImageFilter.GaussianBlur(14))
    im = Image.composite(ImageEnhance.Brightness(im).enhance(.3), im, sh); im.paste(page, pos, pm)
    d = ImageDraw.Draw(im); px = W // 2 + rnd.randint(-40, 40)
    d.ellipse([px - 14, 128, px + 34, 172], fill=(60, 56, 54)); d.ellipse([px - 22, 112, px + 22, 156], fill=(20, 20, 22)); d.ellipse([px - 11, 119, px + 3, 131], fill=(150, 150, 155))
    return grain(im, rng, 6, .35)


def vhs(t, i, n, rng, rnd, post, photo):
    im = crop_photo(photo, i, n, rnd).resize((W // 3, H // 3), Image.BILINEAR)
    r, g, b = im.split(); im = Image.merge("RGB", (ImageChops.offset(r, 2, 0), g, ImageChops.offset(b, -2, 0))).resize((W, H), Image.BICUBIC)
    a = np.asarray(ImageEnhance.Color(im).enhance(.75), "float32") * .88 + 12
    for _ in range(5):
        y, h = rnd.randint(0, H - 60), rnd.randint(4, 26)
        a[y:y + h] = np.roll(a[y:y + h], rnd.choice([-46, -24, 30, 52]), 1) + 9
    a[::3] *= .86; im = grain(Image.fromarray(np.clip(a, 0, 255).astype("uint8")), rng, 13, .4)
    f, lines, size, lh = fit(t, "ital", 900, 260, 62, 44, 1.28, 500); y = (1210 if H == 1350 else 1400) - len(lines) * lh; d = ImageDraw.Draw(im)
    sh, sd = mask()
    for k, l in enumerate(lines): sd.text((W / 2, y + k * lh), l, font=f, fill=255, anchor="ma", stroke_width=9)
    im = Image.composite(Image.new("RGB", (W, H), "black"), im, sh.filter(ImageFilter.GaussianBlur(9))); d = ImageDraw.Draw(im)
    for k, l in enumerate(lines): d.text((W / 2, y + k * lh), l, font=f, fill=(246, 240, 214), anchor="ma", stroke_width=3, stroke_fill=(12, 12, 12))
    return im


def typewriter(t, i, n, rng, rnd, post, photo):
    im = surface(rng, post.setdefault("_p", rnd.choice([(204, 204, 204), (214, 204, 184), (176, 190, 196)])), [(4, 1), (11, .4)], .04, .14, .02)
    f, lines, size, lh = fit(t, "type", 800, 900, 62 if H == 1350 else 76, 42, 1.55); m, d = mask(); y = (rnd.choice([190, 330, 470]) if len(lines) * lh < 620 else 170) + (H - 1350) // 2
    lines = partial(lines, post.get('_shown', 9999))
    for l in lines:
        x = 140
        for ch in l: d.text((x, y + rnd.choice([0, 0, 0, 2, -2])), ch, font=f, fill=rnd.randint(190, 255)); x += f.getlength(ch)
        y += lh
    return grain(ink(im, m, (28, 27, 30), rng, .45, .7), rng, 4, .2)


def photocopy(t, i, n, rng, rnd, post, photo):
    g = ImageOps.autocontrast(ImageOps.grayscale(crop_photo(photo, i, n, rnd)), cutoff=4); a = np.asarray(g, "float32") / 255
    a = np.clip((a - .5) * 1.9 + .47 + rng.normal(size=(H, W)) * .13 + noise(rng, 2) * .04, 0, 1)
    a = np.where(noise(rng, 3) > 3.1, 1 - a, a); a[:, rnd.randint(200, 900)] *= .4
    tint = post.setdefault("_t", rnd.choice([(255, 252, 245), (250, 214, 70), (240, 120, 100)])); im = Image.fromarray((a[..., None] * np.array(tint)).astype("uint8"))
    f, lines, size, lh = fit(t.upper(), "cond", 960, 640, 330, 110, .94); m, d = mask()
    y = 40 if i % 2 == 0 else H - len(lines) * lh - 90
    for l in lines: d.text((60, y), l, font=f, fill=255); y += lh
    back = m.filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.GaussianBlur(3)); im = Image.composite(Image.new("RGB", (W, H), tint), im, back)
    return ink(im, m, (10, 10, 10), rng, .15, 1)


def note(t, i, n, rng, rnd, post, photo):
    im = ImageEnhance.Brightness(crop_photo(photo, i, n, rnd)).enhance(.62); im = grain(ImageEnhance.Contrast(im).enhance(1.12), rng, 11, .5)
    y = post.setdefault("_y", rnd.choice([90, 120, 640])); m = scrawl(t, "hand", (80, y, 900, 560), rnd, 168, 90, .92, 2).rotate(rnd.uniform(-3, 3), Image.BICUBIC)
    m = m.filter(ImageFilter.MaxFilter(3)); sh = m.filter(ImageFilter.GaussianBlur(12)).point(lambda v: min(255, v * 2))
    im = Image.composite(ImageEnhance.Brightness(im).enhance(.35), im, sh); col = post.setdefault("_n", rnd.choice([(255, 255, 250), (255, 232, 90), (255, 150, 140)]))
    return Image.composite(Image.new("RGB", (W, H), col), im, m)


def broken(t, i, n, rng, rnd, post, photo):
    bg, fg = rnd.choice([((62, 14, 10), (190, 128, 84)), ((18, 34, 40), (150, 176, 168)), ((44, 40, 20), (206, 186, 110))])
    im = surface(rng, bg, [(300, 1), (2, .2)], .02, .06, .03); lines = t.split("\n"); size = 104
    while size > 44 and (max(font("ital", size, 700).getlength(l) for l in lines) > 940 or len(lines) * size * 1.22 > 1200): size -= 2
    d = ImageDraw.Draw(im); f = font("ital", size, 700); y = 80
    for l in lines: d.text((70, y), l, font=f, fill=fg); y += size * 1.22
    return grain(im, rng, 3, .15)


def card(t, i, n, rng, rnd, post, photo):
    desk = post.setdefault("_d", rnd.choice([(120, 74, 44), (46, 66, 74), (150, 132, 60), (96, 40, 44)]))
    im = surface(rng, desk, [(5, .5), (60, 1), (2, .3)], .05, .25, .04)
    cw, ch = 940, 1010; page = surface(rng, (240, 234, 216), [(70, 1), (3, .15)], .02, .10, .012).crop((0, 0, cw, ch))
    d = ImageDraw.Draw(page); d.line([0, 170, cw, 170], fill=(206, 84, 80), width=4)
    for y in range(240, ch - 20, 70): d.line([0, y, cw, y], fill=(150, 180, 200), width=2)
    full = Image.new("RGB", (W, H)); full.paste(page, (0, 0)); m, md = mask()
    md.text((60, 62), post.get("topic", "")[:34].upper() if i else "KEEP THIS ONE", font=font("cond", 72), fill=255)
    md.text((cw - 50, 62), f"{i + 1}/{n}", font=font("cond", 72), fill=255, anchor="ra")
    if i == 0: f, lines, size, lh = fit(t, "marker", cw - 130, 700, 118, 60, 1.18); y = 215
    else: f, lines = font("type", 64), wrap(t, font("type", 64), cw - 120); lh = 70; y = 250
    for l in lines: md.text((60, y), l, font=f, fill=255); y += lh
    page = ink(full, m, (30, 34, 60) if i else (24, 24, 26), rng, .2, .7).crop((0, 0, cw, ch))
    ang = rnd.uniform(-4, 4); pm = Image.new("L", (cw, ch), 255).rotate(ang, Image.BICUBIC, expand=True); page = page.rotate(ang, Image.BICUBIC, expand=True)
    pos = ((W - page.width) // 2, (H - page.height) // 2); sh = Image.new("L", (W, H), 0); sh.paste(pm, (pos[0] + 10, pos[1] + 20))
    im = Image.composite(ImageEnhance.Brightness(im).enhance(.35), im, sh.filter(ImageFilter.GaussianBlur(16))); im.paste(page, pos, pm)
    return grain(im, rng, 5, .35)


# sky, sun, ground, ink
SKIES = {"lemon": ((248, 206, 88), (255, 236, 160), (206, 70, 44), (60, 22, 18)), "pool": ((132, 198, 212), (252, 226, 138), (24, 82, 116), (14, 36, 62)),
         "melon": ((240, 134, 114), (255, 208, 146), (38, 88, 64), (54, 12, 24)), "dusk": ((86, 52, 104), (186, 68, 78), (36, 24, 58), (255, 230, 196)),
         "night": ((22, 38, 66), (58, 80, 116), (11, 19, 36), (250, 226, 176)), "mint": ((172, 212, 170), (250, 236, 158), (30, 84, 66), (18, 48, 40)),
         "peach": ((250, 192, 152), (240, 122, 78), (138, 38, 48), (62, 16, 22)), "sand": ((236, 218, 184), (240, 158, 82), (184, 88, 50), (64, 32, 24))}


def summer(t, i, n, rng, rnd, post, photo):
    """The page's own look: a letter from Summer. The sun rises a little on every slide, and the last slide is signed."""
    sky, sun, ground, fg = SKIES[post.get("sky") or post.setdefault("_sky", rnd.choice(list(SKIES)))]
    im = surface(rng, sky, [(3, 1), (1.6, .4)], .016, .03, .016); hz = int(H * .85); up = i / max(1, n - 1)
    big = Image.new("L", (W * 2, H * 2), 0); r = 235; cx, cy = 800 - 130 * up, hz - 20 - (hz - 270) * up
    ImageDraw.Draw(big).ellipse([2 * (cx - r), 2 * (cy - r), 2 * (cx + r), 2 * (cy + r)], fill=255)
    im = Image.composite(surface(rng, sun, [(3, 1), (1.6, .4)], .016, .02, .016), im, big.resize((W, H), Image.LANCZOS))
    im.paste(surface(rng, ground, [(3, 1), (1.6, .4)], .022, .03, .02).crop((0, hz, W, H)), (0, hz))
    t = re.sub(r'"([^"]*)"', "\u201c\\1\u201d", t); d = ImageDraw.Draw(im); last = i == n - 1; room = hz - 230 - (190 if last else 0)
    f, lines, size, lh = fit(t, "summer", 890, room, 124 if i == 0 else 104, 52, 1.14); y = 110 + (room - len(lines) * lh) * (.5 if not last else .35)
    for l in lines: d.text((92, y), l, font=f, fill=fg); y += lh
    if last: d.text((92, y + 44), "love, Summer", font=font("marker", 84), fill=fg)
    d.text((92, (hz + H) // 2), "SUMMER SAVE US", font=font("summer", 40), fill=(255, 238, 208), anchor="lm")
    if not last: d.text((W - 92, (hz + H) // 2), "keep going" if i else "a letter for you", font=font("marker", 38), fill=(255, 238, 208), anchor="rm")
    return grain(im, rng, 3, .06)


def sign(im, style):
    """The page's name under every post, in a colour that reads on that background."""
    if style == "summer": return im
    y = (1712 if style == "message" else 1500) if im.height > 1400 else im.height - (24 if style == "message" else 62); f = font("summer", 34); w = f.getlength("SUMMER SAVE US") / 2
    lum = np.asarray(im.convert("L").crop((int(540 - w), y - 20, int(540 + w), y + 20))).mean()
    c = Image.new("RGB", im.size, (28, 24, 24) if lum > 105 else (244, 232, 212)); m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).text((540, y), "SUMMER SAVE US", font=f, fill=205, anchor="mm")
    return Image.composite(c, im, m)


DRAW = dict(card=card, crt=crt, highlight=highlight, dictionary=dictionary, message=message, paint=paint, stamp=stamp, list=twolist,
            vhs=vhs, typewriter=typewriter, photocopy=photocopy, note=note, broken=broken, summer=summer)


def render(post, folder, photo=None):
    folder = pathlib.Path(folder); folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.jpg"): old.unlink()
    p = dict(post); seed = zlib.crc32(("".join(p["slides"]) + p["style"]).encode()); rnd = random.Random(seed)
    for i, t in enumerate(p["slides"]):
        t = t.replace("'", "’") if p["style"] != "message" else t
        im = DRAW[p["style"]](t, i, len(p["slides"]), np.random.default_rng(seed + i), rnd, p, photo)
        im = sign(im, p["style"])
        im.save(folder / f"{i+1}.jpg", quality=91)
