"""Turns a post into a short vertical video, with sound made from scratch (no licensed music)."""
import pathlib, random, shutil, subprocess, tempfile, wave, zlib
import numpy as np
from PIL import Image
import render

FPS, RATE = 24, 44100


def ffmpeg():
    if shutil.which("ffmpeg"): return "ffmpeg"
    import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()


def tone(freq, sec, vol):
    """A soft, slightly detuned piano-like note."""
    t = np.arange(int(sec * RATE)) / RATE
    w = sum(np.sin(2 * np.pi * freq * k * (1 + d) * t) * a * np.exp(-t * (.9 + k * .7)) for k, a in ((1, 1), (2, .45), (3, .2), (4, .08)) for d in (-.0012, .0014))
    return w * np.minimum(1, t / .012) * vol


def sound(total, cuts, clicks, style, rng, rnd):
    n = int(total * RATE); a = np.zeros(n + RATE * 6); white = rng.normal(size=n)
    hiss = np.convolve(white, np.ones(6) / 6, "same") * (.020 if style == "vhs" else .009)
    t = np.arange(n) / RATE; a[:n] += hiss * (1 + .25 * np.sin(2 * np.pi * .23 * t)) + np.sin(2 * np.pi * 50 * t) * (.012 if style in ("crt", "vhs") else .004)
    root = rnd.choice([110, 123.47, 98]); scale = [1, 1.189, 1.498, 1.782, 2, 2.378]; last = None
    for k, c in enumerate(cuts):
        notes = [scale[0], scale[2]] if k == 0 else [rnd.choice([s for s in scale if s != last])]
        if k == len(cuts) - 1: notes = [1, 1.189, 1.498]
        last = notes[-1]
        for j, m in enumerate(notes):
            s = tone(root * 2 * m, 5, .13 / len(notes) ** .5); p = int((c + j * .16) * RATE); a[p:p + len(s)] += s[:len(a) - p]
        if style in ("crt", "vhs") and k: p = int(c * RATE); a[p:p + 1600] += rng.normal(size=1600) * .05 * np.linspace(1, 0, 1600)
    for c in clicks:
        p = int(c * RATE); L = 900 if style == "typewriter" else 420
        a[p:p + L] += rng.normal(size=L) * np.exp(-np.arange(L) / (L / 7)) * (.16 if style == "typewriter" else .06) * rnd.uniform(.7, 1)
    a = a[:n]; a[-RATE // 2:] *= np.linspace(1, 0, RATE // 2)
    return (np.clip(a / max(.35, np.abs(a).max()) * .8, -1, 1) * 32767).astype("<i2")


def make(post, out, photo=None):
    style = post["style"]; seed = zlib.crc32("".join(post["slides"]).encode()); rnd, rng = random.Random(seed), np.random.default_rng(seed)
    p = dict(post); shots, clicks, cuts, now = [], [], [], 0.0
    old = render.H; render.H = 1350 if style == "message" else 1920
    try:
        for i, t in enumerate(p["slides"]):
            t = t if style == "message" else t.replace("'", "’"); cuts.append(now)
            def draw(shown=None):
                q = dict(p, **({"_shown": shown} if shown is not None else {}))
                state = rnd.getstate(); r = random.Random(seed + i) if style == "typewriter" else rnd
                im = render.DRAW[style](t, i, len(p["slides"]), np.random.default_rng(seed + i), r, q, photo)
                for k, v in q.items():
                    if k.startswith("_") and k != "_shown": p.setdefault(k, v)
                if shown is not None: rnd.setstate(state)
                if im.height != 1920: c = Image.new("RGB", (1080, 1920), (9, 9, 10)); c.paste(im, (0, 285)); im = c
                return np.asarray(render.sign(im, style))
            if style in ("message", "typewriter"):
                step = 2; speed = .075 if style == "message" else .055
                for c in range(step, len(t) + step, step):
                    shots.append((draw(min(c, len(t))), speed * step)); clicks += [now, now + speed]; now += speed * step
                hold = 1.5 if i < len(p["slides"]) - 1 else 2.4; shots.append((shots[-1][0], hold)); now += hold
            else:
                hold = max(2.0, .9 + len(t) * .055) + (.8 if i == len(p["slides"]) - 1 else 0); shots.append((draw(), hold)); now += hold
    finally: render.H = old
    pool = [(rng.normal(size=(480, 270, 1)) * (9 if style == "vhs" else 5)).repeat(4, 0).repeat(4, 1).astype("float32") for _ in range(5)]
    with tempfile.TemporaryDirectory() as tmp:
        wav = f"{tmp}/a.wav"
        with wave.open(wav, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(sound(now, cuts, clicks, style, rng, rnd).tobytes())
        cmd = [ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", wav,
               "-c:v", "libx264", "-preset", "fast", "-crf", "33", "-maxrate", "1700k", "-bufsize", "5M", "-pix_fmt", "yuv420p", "-g", "48",
               "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-movflags", "+faststart", "-shortest", str(out)]
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE); done, clock, f = 0, 0.0, 0
        for img, dur in shots:
            clock += dur; base = img.astype("float32"); first = f
            while f < round(clock * FPS):
                fr = base * (1 + .035 * np.sin(f * .9) * rnd.random()) if style in ("crt", "vhs") else base
                if style in ("crt", "vhs"):
                    fr = np.roll(fr, rnd.choice([0, 0, 0, 1, -1]), 0)
                    if f - first < 3 and f > 3:                         # a tape glitch on every cut
                        y = rnd.randint(0, 1500); fr = fr.copy(); fr[y:y + 260] = np.roll(fr[y:y + 260], rnd.randint(-160, 160), 1) + 25
                    b = (f * 11) % 2300; fr = fr.copy() if fr is base else fr; fr[b:b + 46] += 12
                if f % 2 == 0 or f == first: last = np.clip(fr + pool[rnd.randrange(5)][:, :, :], 0, 255).astype("uint8")
                pr.stdin.write(last.tobytes()); f += 1
        pr.stdin.close()
        if pr.wait(): raise RuntimeError("ffmpeg failed")
    return now
