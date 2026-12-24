"""Exact time warping. rubberband is excellent at even stretching but slips when the inside of every beat is
reshaped, so taal changes go through this: a phase-locked vocoder for notes, short grains for drums."""
import numpy as np, soundfile as sf


def hpss(x, n=2048, hop=512):
    """Split notes (horizontal lines in the spectrum) from strokes (vertical lines)."""
    from scipy.ndimage import median_filter
    from scipy.signal import stft, istft
    _, _, Z = stft(x.T, nperseg=n, noverlap=n - hop)
    A = np.abs(Z).mean(0).astype("f")
    Hh = median_filter(A, (1, 23)); Pp = median_filter(A, (23, 1))
    M = Hh ** 2 / (Hh ** 2 + Pp ** 2 + 1e-12)
    _, h = istft(Z * M, nperseg=n, noverlap=n - hop); h = h.T[:len(x)]
    h = np.pad(h, ((0, len(x) - len(h)), (0, 0)))
    return h.astype("f"), (x - h).astype("f")


def vocoder(x, inv, n_out, N=4096, Hs=1024):
    """x: (samples, channels). inv(out sample) -> in sample."""
    w = np.hanning(N + 1)[:-1]; L = len(x); pad = N
    X = np.pad(x, ((pad, pad + N), (0, 0))); out = np.zeros((n_out + 2 * N, x.shape[1])); nrm = np.zeros(n_out + 2 * N)
    prev = None; bins = np.arange(N // 2 + 1)
    for k in range(0, n_out // Hs + 2):
        c = int(round(float(inv(k * Hs)))); c = min(max(c, 0), L)
        a = c + pad - N // 2
        F = np.fft.rfft(X[a:a + N] * w[:, None], axis=0); mid = F.sum(1)
        if prev is None: rot = np.zeros(len(bins))
        else:
            b = max(0, a - Hs)
            Q = np.fft.rfft((X[b:b + N] * w[:, None]).sum(1))
            th = prev - np.angle(Q)                       # how far the output has turned from the input
            m = np.abs(mid); pk = np.where((m[2:-2] > m[1:-3]) & (m[2:-2] >= m[3:-1]) & (m[2:-2] > m[:-4]) & (m[2:-2] >= m[4:]))[0] + 2
            if len(pk): rot = th[pk[np.clip(np.searchsorted((pk[1:] + pk[:-1]) / 2, bins), 0, len(pk) - 1)]]
            else: rot = th
        Y = F * np.exp(1j * rot)[:, None]; prev = np.angle(mid) + rot
        s = k * Hs + N - N // 2
        out[s:s + N] += np.fft.irfft(Y, axis=0) * w[:, None]; nrm[s:s + N] += w * w
    return (out / np.maximum(nrm, .1)[:, None])[N:N + n_out].astype("f")


def grains(x, inv, n_out, N=1024):
    Hs = N // 2; w = np.hanning(N + 1)[:-1]; X = np.pad(x, ((N, 2 * N), (0, 0))); out = np.zeros((n_out + 2 * N, x.shape[1]))
    for k in range(0, n_out // Hs + 1):
        c = int(round(float(inv(k * Hs)))); c = min(max(c, 0), len(x)); out[k * Hs + N // 2:k * Hs + N // 2 + N] += X[c + N // 2:c + N // 2 + N] * w[:, None]
    return out[N:N + n_out].astype("f")


def warp_file(src, dst, pts, split_drums):
    """pts: [(old second, new second)]"""
    x, sr = sf.read(src, dtype="float32", always_2d=True); p = np.array(pts); n = int(p[-1][1] * sr)
    inv = lambda s: np.interp(s / sr, p[:, 1], p[:, 0]) * sr
    if split_drums: h, d = hpss(x); y = vocoder(h, inv, n) + grains(d, inv, n)
    else: y = vocoder(x, inv, n, N=2048, Hs=512)
    sf.write(dst, y, sr)
