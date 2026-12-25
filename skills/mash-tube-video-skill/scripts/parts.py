"""Split a song into its parts: main singer, backing vocals, chorus, music, bass, drums.
Main singer: Mel-Band RoFormer karaoke model (needs torch and audio-separator), or the lighter MDX-Net KARA 2. Bass and drums: MDX-Net (kuielab)."""
import json, os
import numpy as np, soundfile as sf

SR = 44100
PARTS = [("lead", "Main singer", "#d4af37", "voices"), ("back", "Backing vocals", "#7cf2b0", "voices"), ("chorus", "Chorus", "#8fd0f5", "voices"),
         ("music", "Music", "#c5dc8a", "band"), ("bass", "Bass", "#eda86c", "band"), ("drums", "Drums", "#d9b3f0", "band")]


def mdx(x, model, N, F, T, over=2, H=1024):
    """One MDX-Net model over x (2, samples), overlapping passes, returns the part it was trained on."""
    import onnxruntime as ort
    so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count() or 2
    s = ort.InferenceSession(model, so, providers=["CPUExecutionProvider"]); name = s.get_inputs()[0].name
    C = H * (T - 1); trim = N // 2; gen = C - 2 * trim; w = np.hanning(N + 1)[:-1].astype("f"); d = np.zeros(C + N)
    for k in range(T): d[k * H:k * H + N] += w * w
    n = x.shape[1]; y = np.pad(x, ((0, 0), (trim + gen, trim + 2 * gen))); out = np.zeros((2, y.shape[1] + C), "f"); nr = np.zeros(y.shape[1] + C, "f"); fade = np.hanning(gen + 2)[1:-1] if over > 1 else np.ones(gen)
    for a in range(0, y.shape[1] - C + 1, gen // over):
        z = slice(a + trim, a + trim + gen); nr[z] += fade
        if np.abs(y[:, a:a + C]).max() < 1e-4: continue
        p = np.pad(y[:, a:a + C], ((0, 0), (N // 2, N // 2)), mode="reflect")
        S = np.fft.rfft(np.stack([p[:, k * H:k * H + N] * w for k in range(T)], 1), axis=-1)[:, :, :F].transpose(0, 2, 1)
        X = np.stack([S[0].real, S[0].imag, S[1].real, S[1].imag])[None].astype("f"); X[:, :, :3] = 0
        o = s.run(None, {name: X})[0][0]; Z = np.zeros((2, T, N // 2 + 1), complex); Z[0, :, :F] = (o[0] + 1j * o[1]).T; Z[1, :, :F] = (o[2] + 1j * o[3]).T
        fr = np.fft.irfft(Z, axis=-1) * w; q = np.zeros((2, C + N))
        for k in range(T): q[:, k * H:k * H + N] += fr[:, k]
        out[:, z] += (q / np.maximum(d, 1e-8))[:, N // 2 + trim:N // 2 + C - trim] * fade
    return (out / np.maximum(nr, 1e-6))[:, trim + gen:trim + gen + n].astype("f")


def active(v, sec=.5, floor=.012):
    """Where anybody sings (with 1 second around it)."""
    g = (v ** 2).mean(0); k = int(SR * sec); q = np.array([g[i:i + k].mean() ** .5 for i in range(0, len(g), k)]) > floor
    return np.repeat(np.convolve(q, np.ones(5), "same") > 0, k)[:len(g)]


def lead_roformer(x, on, ckpt, say):
    import torch
    from audio_separator.separator.uvr_lib_v5.roformer.mel_band_roformer import MelBandRoformer
    m = MelBandRoformer(dim=384, depth=6, stereo=True, num_stems=1, time_transformer_depth=1, freq_transformer_depth=1, num_bands=60, dim_head=64, heads=8, attn_dropout=0, ff_dropout=0, flash_attn=True, dim_freqs_in=1025,
                        sample_rate=SR, stft_n_fft=2048, stft_hop_length=441, stft_win_length=2048, stft_normalized=False, mask_estimator_depth=2).eval()
    m.load_state_dict(torch.load(ckpt, map_location="cpu", weights_only=True))
    C = 352800; hop = int(C * .75); n = x.shape[1]; y = np.pad(x, ((0, 0), (hop, C))); on = np.pad(on, (hop, C)); out = np.zeros_like(y); nr = np.zeros(y.shape[1]); d = C - hop; f = np.linspace(0, 1, d + 2)[1:-1]; w = np.concatenate([f, np.ones(C - 2 * d), f[::-1]]); P = range(0, n + hop, hop)
    with torch.inference_mode():
        for i, a in enumerate(P):
            L = min(C, y.shape[1] - a); nr[a:a + L] += w[:L]
            if not on[a:a + L].any(): continue
            o = m(torch.from_numpy(np.pad(y[:, a:a + L], ((0, 0), (0, C - L))).copy())[None])[0].numpy(); out[:, a:a + L] += (o * w)[:, :L]; say(f"  main singer {i + 1}/{len(P)}")
    out = (out / np.maximum(nr, 1e-6))[:, hop:hop + n].astype("f")
    if np.sqrt((out ** 2).mean()) < 1e-4: raise RuntimeError("the strong voice model gave silence: check that rotary-embedding-torch is 0.6.x")
    return out


def chorus_gate(lead, back):
    """Where the group sings out loud: the other voices come close to the main singer, or sing without them. 0..1 per sample."""
    h = SR // 50; k = back.shape[1] // h; e = lambda a: np.convolve(np.pad((a[:, :k * h].reshape(2, k, h) ** 2).mean((0, 2)), 12, "edge"), np.ones(25) / 25, "valid")
    b, l = 10 * np.log10(e(back) + 1e-10), 10 * np.log10(e(lead) + 1e-10); d = b - np.maximum(l, -40); on = np.zeros(k, bool); s = False
    for i in range(k):
        s = b[i] > -36 and d[i] > (-13 if s else -9); on[i] = s
    def runs(v):
        q = np.flatnonzero(np.diff(np.concatenate([[0], v.astype(int), [0]]))); return list(zip(q[::2], q[1::2]))
    for a, z in runs(~on):
        if z - a < 40 and a > 0 and z < k: on[a:z] = True          # breaths under 0.8 s stay inside the chorus
    for a, z in runs(on):
        if z - a < 60: on[a:z] = False                             # shorter than 1.2 s is no chorus
    g = np.convolve(np.pad(np.repeat(on.astype("f"), h), (0, back.shape[1] - k * h), "edge"), np.hanning(int(SR * .08)) / np.hanning(int(SR * .08)).sum(), "same")
    return g.astype("f"), [(round(float(a * h / SR), 1), round(float(z * h / SR), 1)) for a, z in runs(on)]


def split(P, models, say=print, lead=None):
    """P/song.wav, voice.wav, music.wav -> P/parts/*.wav. The parts add up to the song exactly."""
    O = P + "/parts"; os.makedirs(O, exist_ok=True); rd = lambda f: sf.read(f, dtype="float32", always_2d=True)[0].T
    x, v = rd(P + "/song.wav"), rd(P + "/voice.wav"); info = {}
    if lead is None:
        on = active(v)
        try: lead = lead_roformer(x, on, models["strong"], say); info["main_singer"] = "Mel-Band RoFormer karaoke"
        except (ImportError, FileNotFoundError, RuntimeError) as e:
            say(f"  using the lighter voice model ({e})"); lead = v - mdx(v * on, models["kara"], 5120, 2048, 256) * 1.065; info["main_singer"] = "MDX-Net KARA 2"
    back = v - lead; g, seg = chorus_gate(lead, back); m = x - v; say("  bass and drums")
    dr = mdx(m, models["drums"], 4096, 2048, 128); ba = mdx(m - dr, models["bass"], 16384, 2048, 256)
    out = dict(lead=lead, back=back * (1 - g), chorus=back * g, music=m - dr - ba, bass=ba, drums=dr); db = lambda a: round(float(20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-7)), 1)
    for k, a in out.items(): sf.write(f"{O}/{k}.wav", a.T, SR)
    info.update(chorus=seg, loudness={k: db(a) for k, a in out.items()}); json.dump(info, open(O + "/parts.json", "w"), indent=1); return info


def ready(P): return all(os.path.exists(f"{P}/parts/{k}.wav") for k, *_ in PARTS)
