"""The song's own sound as numbers for the picture: bars that follow the music, loudness per line, the best minute for a short."""
import base64, subprocess
import numpy as np

SR, FPS, BANDS = 22050, 30, 32


def pcm(path): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, "f4")


def bars(path):
    """32 bands, 30 times a second, one byte each. They jump up at once and fall slowly, so they feel like the beat."""
    x = pcm(path); n = 2048; hop = SR // FPS; N = max(1, len(x) // hop); x = np.pad(x, (n // 2, n)); w = np.hanning(n).astype("f4"); fr = np.fft.rfftfreq(n, 1 / SR); e = np.geomspace(60, 9000, BANDS + 1)
    pick = [np.where((fr >= a) & (fr < b))[0] for a, b in zip(e, e[1:])]; pick = [p if len(p) else np.array([np.abs(fr - a).argmin()]) for p, a in zip(pick, e)]
    out = np.empty((N, BANDS), "f4")
    for s in range(0, N, 1500):
        k = np.arange(s, min(N, s + 1500)); m = np.abs(np.fft.rfft(x[k[:, None] * hop + np.arange(n)[None]] * w, axis=1))
        for i, p in enumerate(pick): out[k, i] = np.log1p(m[:, p].mean(1) * 4)
    out = np.clip(out / (np.percentile(out, 99.5, axis=0) + 1e-6), 0, 1)
    for i in range(1, N): out[i] = np.maximum(out[i], out[i - 1] * .82)
    return dict(bands=BANDS, fps=FPS, data=base64.b64encode((out * 255).astype("u1").tobytes()).decode())


def loud(path, spans):
    x = pcm(path); return [float(np.sqrt(np.mean(x[int(a * SR):max(int(a * SR) + 1, int(b * SR))] ** 2) + 1e-12)) for a, b in spans]


def best_part(lines, path, length=58.0, beat=.6):
    """The strongest stretch that starts and ends with whole lines: much singing, high energy, and words that come back (the hook)."""
    l = loud(path, [(q["start"], q["end"]) for q in lines]); top = max(l); seen = {}
    for q in lines: seen[q["text"]] = seen.get(q["text"], 0) + 1
    best = (-1, 0, length)
    for i, a in enumerate(lines):
        t0 = max(0, a["start"] - min(beat * 2, a["start"] - lines[i - 1]["end"] if i else beat * 2)); j = i; s = 0
        while j < len(lines) and lines[j]["end"] + .8 - t0 <= length: q = lines[j]; s += (q["end"] - q["start"]) * (l[j] / top + .25 * min(3, seen[q["text"]] - 1)); j += 1
        if j > i and s > best[0] + 1e-6: best = (s, t0, min(lines[j - 1]["end"] + .8, lines[j]["start"] if j < len(lines) else 1e9))
    return round(best[1], 3), round(best[2], 3)
