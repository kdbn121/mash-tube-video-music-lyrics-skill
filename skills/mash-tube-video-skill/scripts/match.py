"""Give a song the scale, loy and taal of a reference."""
import subprocess, os
import numpy as np, soundfile as sf
import beats as B

SR = 44100


def semitones(src, ref):
    """Smallest move that puts the song in the reference scale (relative major/minor counts as the same notes)."""
    a = src["pc"] + (3 if src["mode"] == "minor" else 0); b = ref["pc"] + (3 if ref["mode"] == "minor" else 0)
    d = (b - a) % 12
    return d - 12 if d > 6 else d


def place(i, taal, sam):
    """Beat number i of the song -> (start in beats, length in beats) inside the avartan of this taal."""
    b = taal["beats"]; n = len(b); c, q = divmod(i - sam, n); m = n / sum(b)
    return sam + c * n + sum(b[:q]) * m, b[q] * m


def reshape(beats, total, bpm, sp, taal, sam, strength, inner):
    """[(source second, new second)]: every beat gets its matras of the taal, the pulses inside move with it."""
    P = 60 / bpm; b = np.array(beats); med = np.median(np.diff(b)); lead = b[0] * P / med; pts = [(0.0, 0.0)]
    for i in range(len(b) - 1):
        a, w = place(i, taal, sam); m = taal["beats"][(i - sam) % len(taal["beats"])]
        for k in range(sp):
            even = i + k / sp; new = a + inner[str(sp)][str(m)][k] * w; pts.append((b[i] + (b[i + 1] - b[i]) * k / sp, lead + (even + (new - even) * strength) * P))
    pts.append((b[-1], lead + (len(b) - 1) * P)); end = pts[-1][1] + max(0, total - b[-1]) * P / med
    if total > b[-1]: pts.append((total, end))
    out = [pts[0]]
    for p in pts[1:]:
        if p[0] <= total and p[0] > out[-1][0] + .02 and p[1] > out[-1][1] + .02: out.append(p)
    if total - out[-1][0] > .02: out.append((total, out[-1][1] + (total - out[-1][0]) * P / med))
    else: out[-1] = (total, out[-1][1])
    return out


def time_map(beats, total, bpm):
    """Even stretch: every beat pinned to the new loy."""
    one = dict(beats=[1]); return reshape(beats, total, bpm, 1, one, 0, 0, {"1": {"1": [0]}})


def rubber(src, dst, tm, semis, formant):
    info = sf.info(src); mp = dst + ".map"
    with open(mp, "w") as f:
        # the very first and last points make rubberband divide by zero, which silently drops the pitch change
        for a, c in tm:
            if .02 < a < tm[-1][0] - .02: f.write(f"{min(int(a * info.samplerate), info.frames)} {int(c * info.samplerate)}\n")
    r = subprocess.run(["rubberband", "-q", "-3", "-D", f"{tm[-1][1]:.4f}", "-M", mp, "-p", str(semis)] + (["-F"] if formant else []) + [src, dst], capture_output=True, text=True)
    if r.returncode or "NaN" in r.stderr: raise RuntimeError("rubberband failed: " + r.stderr[-400:])
    os.remove(mp)


# ---------- percussion: dholak and tabla built from drum physics (no samples, no licence worries) ----------
def _env(n, d): return np.exp(-np.arange(n) / SR / d)


def bayan(gl=1.0, d=.28, f=82):
    n = int(SR * .55); t = np.arange(n) / SR
    fr = f * (1 + .55 * np.exp(-t / .018) + .22 * gl * np.exp(-((t - .13) / .07) ** 2))
    x = np.sin(2 * np.pi * np.cumsum(fr) / SR) * _env(n, d) + .25 * np.sin(4 * np.pi * np.cumsum(fr) / SR) * _env(n, d * .4)
    k = np.random.default_rng(1).normal(size=n) * _env(n, .004) * .18
    return x + k


def dayan(f0, kind):
    n = int(SR * .5); t = np.arange(n) / SR; rng = np.random.default_rng(2)
    p = {"na": ((1, .25, .05), (2, 1, .11), (3, .75, .09), (4, .3, .05), (5.02, .2, .035)),
         "tin": ((1, 1, .22), (2, .45, .14), (3, .2, .07)), "ti": ((2.1, .5, .02), (3.3, .4, .015), (4.7, .3, .012))}[kind]
    x = sum(a * np.sin(2 * np.pi * f0 * r * t) * _env(n, d) for r, a, d in p)
    nz = rng.normal(size=n); nz = nz - np.convolve(nz, np.ones(9) / 9, "same")
    return x * .6 + nz * _env(n, .003 if kind != "ti" else .009) * (.35 if kind != "ti" else .5)


def shaker():
    n = int(SR * .09); nz = np.random.default_rng(3).normal(size=n); nz = np.diff(np.diff(nz, prepend=0), prepend=0)
    e = np.minimum(1, np.arange(n) / (SR * .012)) * _env(n, .022)
    return nz * e * .16


def strokes(f0):
    return {"Dha": [(bayan(1), .95), (dayan(f0, "na"), .75)], "Dhi": [(bayan(.6), .8), (dayan(f0, "tin"), .55)], "Ge": [(bayan(1.6, .2), .55)], "Na": [(dayan(f0, "na"), .62)],
            "Ti": [(dayan(f0, "ti"), .5)], "Ka": [(dayan(f0 * .6, "ti"), .5)], "Tu": [(dayan(f0, "tin"), .7)]}


def drum_pitch(pc):
    f = 440 * 2 ** ((pc - 9) / 12)
    while f > 420: f /= 2
    while f < 260: f *= 2
    return f


def theka(taal, hits, total, lead, bpm, pc, sam, level_at):
    """Render the taal for the whole song. level_at(new second) -> 0..1 follows the music so quiet parts stay quiet."""
    P = 60 / bpm; bols = taal["bols"]; mat = len(taal["beats"]) * P / len(bols); S = strokes(drum_pitch(pc)); sh = shaker(); rng = np.random.default_rng(7)
    head = set(np.cumsum([0] + taal["vibhag"][:-1]).tolist()); out = np.zeros((int((total + 1) * SR), 2)); n = len(bols); start = lead + sam * P
    i = -int(start / mat)
    while start + i * mat < total - .3:
        t0 = start + i * mat; q = i % n; h = hits[bols[q]]; g0 = level_at(t0)
        for k, name in enumerate(h):
            t = t0 + k * mat / len(h); g = level_at(t)
            if t < 0 or g < .02 or not name: continue
            j = max(0, int((t + rng.normal(0, .002)) * SR)); acc = (1 if q == 0 else .88 if q in head else .72) * (1 if len(h) == 1 else .8)
            for s, a in S[name]:
                m = min(len(s), len(out) - j); v = s[:m] * a * acc * g * (1 + rng.normal(0, .05)); out[j:j + m, 0] += v * .64; out[j:j + m, 1] += v * .76
        if g0 > .02 and t0 >= 0:
            j = int(t0 * SR); m = min(len(sh), len(out) - j); v = sh[:m] * g0 * (.9 if q % 2 == 0 else .55); out[j:j + m, 0] += v * .5; out[j:j + m, 1] += v * .9
        i += 1
    return out[:int(total * SR)]


def level(m, sr):
    """How full the music is, 20 times a second."""
    h = sr // 20; k = len(m) // h; e = np.sqrt((m[:k * h].reshape(k, -1) ** 2).mean(1))
    e = np.convolve(np.pad(e, 10, "edge"), np.ones(21) / 21, "valid"); return np.clip(e / (np.percentile(e, 80) + 1e-9), 0, 1.15)


def loud(src, dst, lufs=-14):
    import json, re
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", f"loudnorm=I={lufs}:TP=-1.2:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(re.findall(r"\{[^{}]+\}", r)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", f"loudnorm=I={lufs}:TP=-1.2:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true", "-ar", "48000", dst], check=True)


def mix(music, voice, out_dir, want, lead):
    """Karaoke (no singer) and sing-along (with singer) masters."""
    m, sr = sf.read(music, always_2d=True); v, _ = sf.read(voice, always_2d=True)
    n = min(len(m), len(v)); m, v = m[:n], v[:n]
    if want["tabla"] > 0:
        A = B.taals(); T = next(t for t in A["taals"] if t["id"] == want["taal"]); e = level(m, sr)
        g = theka(T, A["hits"], n / sr, lead, want["bpm"], want["pc"], want["sam"], lambda t: float(np.interp(t * 20, np.arange(len(e)), e)))[:n]
        g *= want["tabla"] * np.sqrt((m ** 2).mean()) / (np.sqrt((g ** 2).mean()) + 1e-9); m = m * .94 + g
    sf.write(out_dir + "/k_raw.wav", (m / max(1, abs(m).max())).astype("f"), sr)
    s = m * .92 + v * 1.06
    sf.write(out_dir + "/s_raw.wav", (s / max(1, abs(s).max())).astype("f"), sr)
    loud(out_dir + "/k_raw.wav", out_dir + "/karaoke.wav"); loud(out_dir + "/s_raw.wav", out_dir + "/singalong.wav")
    for f in ("/k_raw.wav", "/s_raw.wav"): os.remove(out_dir + f)


def convert(music, voice, song, want, work, total):
    """want: bpm, semitones, taal, reshape (False = the song keeps its own groove), sam. Returns the files and the voice time map."""
    import warp as W
    from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
    A = B.taals(); T = next(t for t in A["taals"] if t["id"] == want["taal"]); sp = B.TAAL[song["taal"]]["pulse"]; semis = want["semitones"]
    even = time_map(song["beats"], total, want["bpm"]); k = np.array(even); lead = even[1][1]
    j = [(music, work + "/music_even.wav", even, semis, False), (voice, work + "/voice_even.wav", even, semis, True)]
    with ThreadPoolExecutor(2) as e: list(e.map(lambda q: rubber(*q), j))
    if not want["reshape"] or all(x == sp for x in T["beats"]): return dict(music=j[0][1], voice=j[1][1], map=even, lead=lead)
    tm = reshape(song["beats"], total, want["bpm"], sp, T, want["sam"], 1.0, A["inner"]); tv = reshape(song["beats"], total, want["bpm"], sp, T, want["sam"], .75, A["inner"])
    f = lambda pts: [(float(np.interp(s, k[:, 0], k[:, 1])), d) for s, d in pts]
    with ProcessPoolExecutor(2) as e:
        r = [e.submit(W.warp_file, work + "/music_even.wav", work + "/music_new.wav", f(tm), True), e.submit(W.warp_file, work + "/voice_even.wav", work + "/voice_new.wav", f(tv), False)]
        [x.result() for x in r]
    return dict(music=work + "/music_new.wav", voice=work + "/voice_new.wav", map=tv, lead=lead)


def find_sam(lines, beats):
    """The sam: the beat (1 of 4) where most sung lines begin."""
    b = np.array(beats); r = [int(round(float(np.interp(l["start"], b, np.arange(len(b)))))) % 4 for l in lines]
    return max(range(4), key=r.count) if r else 1
