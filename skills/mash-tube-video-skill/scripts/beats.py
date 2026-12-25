"""Loy (tempo), taal (pulse family) and scale (key), measured the same way for a file or a reference."""
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
H = 256
NAMES = "C C# D D# E F F# G G# A A# B".split()
MAJ = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MIN = np.array([6.33, 2.68, 3.52, 5.38, 2.6, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
# theka: strokes for one cycle; matra per pulse
TAAL = {"keherwa": dict(matra=8, pulse=4, bols="Dha Ge Na Ti Na Ka Dhi Na", vibhag="4+4"),
        "dadra": dict(matra=6, pulse=3, bols="Dha Dhi Na Dha Tu Na", vibhag="3+3")}


def taals():
    """Every taal the engine knows, with bols, vibhag and how many matras each song beat gets (scenes/taals.json)."""
    import json, os
    return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scenes", "taals.json"), encoding="utf8"))


def onset(y):
    f = 0
    for b in ((30, 150), (150, 1800), (1800, 15000)):
        z = sosfilt(butter(2, b, "bandpass", fs=SR, output="sos"), y)
        n = len(z) // H
        e = np.log(1e-3 + np.sqrt((z[:n * H].reshape(n, H) ** 2).mean(1)))
        f = f + np.maximum(0, e[4:] - e[:-4])
    return f, (np.arange(len(f)) + 2) * H / SR


def comb(o, t, f):
    """How strongly the onsets repeat f times a second (0..1), and where in the cycle."""
    c = (o * np.exp(-2j * np.pi * t * f)).sum() / o.sum()
    return abs(c), (-np.angle(c) / 2 / np.pi) % 1 / f


def tempo(o, t, lo=66, hi=170):
    bpm = np.arange(lo, hi, .05)
    # evaluate on 60 s windows so a slow drift does not smear the peak
    w = 60.0; T = np.arange(0, max(1, t[-1] - w / 2), w / 2)
    def band(k):
        s = np.zeros(len(bpm))
        for a in T:
            m = (t >= a) & (t < a + w); oo, tt = o[m], t[m]
            step = 1 / (2 * hi / 60 * 4.5)
            s += np.abs(np.exp(-2j * np.pi * np.outer(bpm * k / 60, tt)) @ oo) / max(oo.sum(), 1e-9)
        return s / len(T)
    B = {k: band(k) for k in (1, 2, 3, 4)}
    pref = np.exp(-.5 * (np.log2(bpm / 104) / .55) ** 2)
    sc = (B[1] + .7 * B[2] + np.maximum(B[3], B[4])) * pref
    i = int(sc.argmax())
    tri, quad = float(B[3][i]), float(B[4][i])
    return float(bpm[i]), ("dadra" if tri > quad * 1.25 else "keherwa"), tri, quad


def beat_times(o, t, bpm, pulses):
    """Beat positions with slow drift followed (AI songs and live bands both wander)."""
    P = 60 / bpm; f = pulses / P; win = 14.0
    c = np.arange(0, t[-1] + 4, 4.0); ph = []; wt = []
    for a in c:
        m = np.abs(t - a) < win / 2
        z = (o[m] * np.exp(-2j * np.pi * t[m] * f)).sum() if m.any() else 0
        ph.append(np.angle(z)); wt.append(abs(z))
    ph = np.unwrap(ph); wt = np.array(wt) + 1e-6
    k = np.exp(-.5 * (np.arange(-4, 5) / 1.8) ** 2)
    ph = np.convolve(np.pad(ph * wt, 4, "edge"), k, "valid") / np.convolve(np.pad(wt, 4, "edge"), k, "valid")
    off = -ph / (2 * np.pi * f)
    best = max(range(pulses), key=lambda q: sum(np.interp(np.arange(0, t[-1], P) + np.interp(np.arange(0, t[-1], P), c, off) + q / f, t, o)))
    n = np.arange(-2, int(t[-1] / P) + 4)
    g = n * P + best / f
    b = g + np.interp(g, c, off)
    return b[(b >= 0) & (b <= t[-1] + P)]


def key(y):
    """Chroma from spectral peaks, matched to major and minor profiles."""
    from scipy.signal import stft
    d = y[::4]; sr = SR // 4
    f, _, Z = stft(d, sr, nperseg=8192, noverlap=4096)
    A = np.abs(Z); pk = (A > np.roll(A, 1, 0)) & (A > np.roll(A, -1, 0)) & (f[:, None] > 80) & (f[:, None] < 2000)
    A = np.where(pk, A, 0); A = A / (A.sum(0) + 1e-9)
    pc = np.zeros(12)
    ii = np.where((f > 80) & (f < 2000))[0]
    np.add.at(pc, np.round(69 + 12 * np.log2(f[ii] / 440)).astype(int) % 12, A[ii].sum(1))
    r = [(float(np.corrcoef(np.roll(k, i), pc)[0, 1]), i, m) for m, k in (("major", MAJ), ("minor", MIN)) for i in range(12)]
    r.sort(reverse=True)
    return dict(tonic=NAMES[r[0][1]], mode=r[0][2], confidence=round(r[0][0], 2), pc=r[0][1], next=f"{NAMES[r[1][1]]} {r[1][2]}")


def load(path):
    import subprocess
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "f4").copy()


def analyse(path):
    y = load(path); o, t = onset(y); bpm, taal, tri, quad = tempo(o, t)
    k = key(y)
    return dict(seconds=round(len(y) / SR, 2), bpm=round(bpm, 2), taal=taal, triple_pulse=round(tri, 3), quad_pulse=round(quad, 3), key=k,
                beats=[round(float(b), 4) for b in beat_times(o, t, bpm, TAAL[taal]["pulse"])])
