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


def warp(pos, src_pulse, dst_pulse, strength):
    """Move the inner pulses of a beat from one taal family to the other. pos = 0..1 inside the beat."""
    if src_pulse == dst_pulse or strength == 0: return [(0, 0)]
    if src_pulse == 3: m = [(0, 0), (1 / 3, 1 / 2), (2 / 3, 3 / 4)]           # 1 . 2 3  ->  1 . & a
    else: m = [(0, 0), (1 / 4, 1 / 6), (1 / 2, 1 / 3), (3 / 4, 2 / 3)]
    return [(x, x + (y - x) * strength) for x, y in m]


def time_map(beats, total, bpm, sp, dp, strength):
    """[(source second, new second)] with every beat pinned to the new loy."""
    P = 60 / bpm; b = np.array(beats); lead = b[0] * (P / np.median(np.diff(b))); pts = [(0.0, 0.0)]
    for i in range(len(b) - 1):
        for x, y in warp(0, sp, dp, strength):
            pts.append((b[i] + x * (b[i + 1] - b[i]), lead + (i + y) * P))
    pts.append((b[-1], lead + (len(b) - 1) * P))
    if total > b[-1]: pts.append((total, pts[-1][1] + (total - b[-1]) * P / np.median(np.diff(b))))
    out = [pts[0]]
    for p in pts[1:]:
        if p[0] <= total and p[0] > out[-1][0] + .02 and p[1] > out[-1][1] + .02: out.append(p)
    if total - out[-1][0] > .02: out.append((total, out[-1][1] + (total - out[-1][0]) * P / np.median(np.diff(b))))
    else: out[-1] = (total, out[-1][1])
    return out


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


def theka(taal, total, first, bpm, tonic, level_at):
    """Render the taal for the whole song. level_at(time) -> 0..1 follows the music so quiet parts stay quiet."""
    T = B.TAAL[taal]; step = 60 / bpm / T["pulse"]; f0 = 440 * 2 ** ((tonic - 9) / 12)
    while f0 > 420: f0 /= 2
    while f0 < 260: f0 *= 2
    S = {"Dha": [(bayan(1), .95), (dayan(f0, "na"), .75)], "Dhi": [(bayan(.6), .8), (dayan(f0, "tin"), .55)], "Dhin": [(bayan(.6), .8), (dayan(f0, "tin"), .55)],
         "Ge": [(bayan(1.6, .2), .55)], "Na": [(dayan(f0, "na"), .62)], "Ti": [(dayan(f0, "ti"), .5)], "Ka": [(dayan(f0 * .6, "ti"), .5)],
         "Tu": [(dayan(f0, "tin"), .7)]}
    bols = T["bols"].split(); acc = [1, .62, .8, .6, .85, .6, .95, .72] if taal == "keherwa" else [1, .7, .75, .9, .7, .75]
    out = np.zeros((int((total + 1) * SR), 2)); sh = shaker(); rng = np.random.default_rng(7)
    i = 0; t = first
    while t > step * len(bols): t -= step * len(bols)
    while t < total - .3:
        g = level_at(t)
        if g > .02:
            q = i % len(bols); j = int((t + rng.normal(0, .002)) * SR); j = max(0, j)
            for s, a in S[bols[q]]:
                m = min(len(s), len(out) - j); v = s[:m] * a * acc[q] * g * (1 + rng.normal(0, .05))
                pan = .5 if s is S.get("Ge", [(0,)])[0][0] else .56
                out[j:j + m, 0] += v * (1 - pan) * 1.4; out[j:j + m, 1] += v * pan * 1.4
            m = min(len(sh), len(out) - j); v = sh[:m] * g * (.9 if q % 2 == 0 else .55); out[j:j + m, 0] += v * .5; out[j:j + m, 1] += v * .9
        i += 1; t += step
    return out[:int(total * SR)]


def loud(src, dst, lufs=-14):
    import json, re
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", f"loudnorm=I={lufs}:TP=-1.2:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(re.findall(r"\{[^{}]+\}", r)[-1])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", f"loudnorm=I={lufs}:TP=-1.2:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true", "-ar", "48000", dst], check=True)


def mix(music, voice, out_dir, taal, bpm, tonic, first, groove=.42, retaal=True):
    """Karaoke (no singer) and sing-along (with singer) masters."""
    m, sr = sf.read(music, always_2d=True); v, _ = sf.read(voice, always_2d=True)
    n = min(len(m), len(v)); m, v = m[:n], v[:n]
    h = sr // 20; k = n // h
    e = np.sqrt((m[:k * h].reshape(k, -1) ** 2).mean(1)); e = np.convolve(np.pad(e, 10, "edge"), np.ones(21) / 21, "valid"); e = np.clip(e / (np.percentile(e, 80) + 1e-9), 0, 1.15)
    if retaal:
        g = theka(taal, n / sr, first, bpm, tonic, lambda t: float(np.interp(t * 20, np.arange(k), e)))[:n]
        g *= groove * np.sqrt((m ** 2).mean()) / (np.sqrt((g ** 2).mean()) + 1e-9)
        m = m * .94 + g
    sf.write(out_dir + "/k_raw.wav", (m / max(1, abs(m).max())).astype("f"), sr)
    s = m * .92 + v * 1.06
    sf.write(out_dir + "/s_raw.wav", (s / max(1, abs(s).max())).astype("f"), sr)
    loud(out_dir + "/k_raw.wav", out_dir + "/karaoke.wav"); loud(out_dir + "/s_raw.wav", out_dir + "/singalong.wav")
    for f in ("/k_raw.wav", "/s_raw.wav"): os.remove(out_dir + f)


def convert(music, voice, song, ref, work, total, retaal=True):
    """Stretch evenly and change scale with rubberband, then reshape each beat with the exact warp. Returns the voice time map."""
    import warp as W
    from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
    semis = semitones(song["key"], ref["key"]); sp, dp = B.TAAL[song["taal"]]["pulse"], B.TAAL[ref["taal"]]["pulse"]
    even = time_map(song["beats"], total, ref["bpm"], sp, sp, 0); k = np.array(even)
    j = [(music, work + "/music_even.wav", even, semis, False), (voice, work + "/voice_even.wav", even, semis, True)]
    with ThreadPoolExecutor(2) as e: list(e.map(lambda q: rubber(*q), j))
    first = even[1][1]
    if sp == dp or not retaal: return dict(music=work + "/music_even.wav", voice=work + "/voice_even.wav", map=even, first=first, semis=semis, retaal=False)
    tm = time_map(song["beats"], total, ref["bpm"], sp, dp, 1.0); tv = time_map(song["beats"], total, ref["bpm"], sp, dp, .75)
    f = lambda pts: [(float(np.interp(s, k[:, 0], k[:, 1])), d) for s, d in pts]
    with ProcessPoolExecutor(2) as e:
        r = [e.submit(W.warp_file, work + "/music_even.wav", work + "/music_new.wav", f(tm), True), e.submit(W.warp_file, work + "/voice_even.wav", work + "/voice_new.wav", f(tv), False)]
        [x.result() for x in r]
    return dict(music=work + "/music_new.wav", voice=work + "/voice_new.wav", map=tv, first=first, semis=semis, retaal=True)
