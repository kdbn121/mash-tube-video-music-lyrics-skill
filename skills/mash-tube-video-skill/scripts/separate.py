"""Split a song into vocals and music with an MDX-Net model on the CPU."""
import numpy as np, soundfile as sf

N, H, F, T = 7680, 1024, 3072, 256


def split(src_wav, model, voc_out, mus_out, log=print):
    import onnxruntime as ort
    import os
    so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count() or 2
    s = ort.InferenceSession(model, so, providers=["CPUExecutionProvider"]); name = s.get_inputs()[0].name
    x, sr = sf.read(src_wav, dtype="float32", always_2d=True); x = x.T
    assert sr == 44100, "convert to 44.1 kHz first"
    if len(x) == 1: x = np.repeat(x, 2, 0)
    C = H * (T - 1); trim = N // 2; gen = C - 2 * trim; pad = gen - x.shape[1] % gen
    y = np.concatenate([np.zeros((2, trim), "f"), x, np.zeros((2, pad + trim), "f")], 1)
    w = np.hanning(N + 1)[:-1].astype("f"); res = []; n = 0; total = (y.shape[1] - 2 * trim) // gen
    d = np.zeros(C + N)
    for k in range(T): d[k * H:k * H + N] += w * w
    while n + C <= y.shape[1] + 1 and len(res) < total:
        p = np.pad(y[:, n:n + C], ((0, 0), (N // 2, N // 2)), mode="reflect")
        S = np.fft.rfft(np.stack([p[:, k * H:k * H + N] * w for k in range(T)], 1), axis=-1)[:, :, :F].transpose(0, 2, 1)
        X = np.stack([S[0].real, S[0].imag, S[1].real, S[1].imag])[None].astype("f"); X[:, :, :3] = 0
        o = s.run(None, {name: X})[0][0]
        Z = np.zeros((2, T, N // 2 + 1), complex); Z[0, :, :F] = (o[0] + 1j * o[1]).T; Z[1, :, :F] = (o[2] + 1j * o[3]).T
        fr = np.fft.irfft(Z, axis=-1) * w; out = np.zeros((2, C + N))
        for k in range(T): out[:, k * H:k * H + N] += fr[:, k]
        res.append((out / np.maximum(d, 1e-8))[:, N // 2:N // 2 + C][:, trim:-trim]); n += gen
        if len(res) % 10 == 0: log(f"  separating vocals {len(res)}/{total}")
    v = np.concatenate(res, 1)[:, :x.shape[1]]
    v = np.pad(v, ((0, 0), (0, x.shape[1] - v.shape[1]))) * 1.009
    sf.write(voc_out, v.T.astype("f"), sr); sf.write(mus_out, (x - v).T.astype("f"), sr)
