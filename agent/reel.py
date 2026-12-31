"""Turns a post into a short vertical video, with sound made from scratch (no licensed music)."""
import pathlib, random, shutil, subprocess, tempfile, wave, zlib
import numpy as np
import render

FPS, RATE = 30, 44100


def ffmpeg():
    if shutil.which("ffmpeg"): return "ffmpeg"
    import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()


def tone(freq, sec, vol):
    """A soft, slightly detuned piano-like note."""
    t = np.arange(int(sec * RATE)) / RATE
    w = sum(np.sin(2 * np.pi * freq * k * (1 + d) * t) * a * np.exp(-t * (.9 + k * .7)) for k, a in ((1, 1), (2, .45), (3, .2), (4, .08)) for d in (-.0012, .0014))
    return w * np.minimum(1, t / .012) * vol


def sound(total, cuts, rng, rnd):
    """Used only when Meta offers no music: a few slow, soft notes."""
    n = int(total * RATE); a = np.zeros(n + RATE * 6); root = rnd.choice([110, 123.47, 98]); scale = [1, 1.26, 1.498, 1.682, 2, 2.52]; last = None
    for k, c in enumerate(cuts):
        notes = [1, 1.498] if k == 0 else [1, 1.26, 1.498] if k == len(cuts) - 1 else [rnd.choice([s for s in scale if s != last])]
        last = notes[-1]
        for j, m in enumerate(notes):
            s = tone(root * 2 * m, 5, .13 / len(notes) ** .5); p = int((c + j * .16) * RATE); a[p:p + len(s)] += s[:len(a) - p]
    a = a[:n]; a[-RATE // 2:] *= np.linspace(1, 0, RATE // 2)
    return (np.clip(a / max(.35, np.abs(a).max()) * .8, -1, 1) * 32767).astype("<i2")


def make(post, out, photo=None):
    """The words appear line by line on flat colour."""
    seed = zlib.crc32("".join(post["slides"]).encode()); rnd, rng = random.Random(seed), np.random.default_rng(seed)
    render.pair(post); shots, cuts, now = [], [], 0.0
    for i, t in enumerate(post["slides"]):
        cuts.append(now); _, n = render.slide(t, False, post, None, True)
        for k in range(1, n + 1):
            dur = .45 if k < n else 1.5 + len(t) * .03 + (1.2 if i == len(post["slides"]) - 1 else 0)
            shots.append((np.asarray(render.slide(t, False, post, k, True)[0]), dur)); now += dur
    with tempfile.TemporaryDirectory() as tmp:
        wav = f"{tmp}/a.wav"
        with wave.open(wav, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(sound(now, cuts, rng, rnd).tobytes())
        cmd = [ffmpeg(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-", "-i", wav,
               "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p", "-g", "48",
               "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-movflags", "+faststart", "-shortest", str(out)]
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE); clock, f = 0.0, 0
        for img, dur in shots:
            clock += dur; data = img.tobytes()
            while f < round(clock * FPS): pr.stdin.write(data); f += 1
        pr.stdin.close()
        if pr.wait(): raise RuntimeError("ffmpeg failed")
    return now
