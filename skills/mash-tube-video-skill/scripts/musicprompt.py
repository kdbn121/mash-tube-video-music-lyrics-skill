"""Listen to a song and write a ready prompt for Suno, Mozart AI and other music makers.
Measured: loy, taal, scale, loudness curve, sections, instruments and singer (CED audio tagger, 527 sound classes)."""
import csv, json, os
import numpy as np
import beats as B

SR = 16000


# ---------- the tagger's own spectrogram (torchaudio style, 64 mel bands) ----------
def _mel(n_mels=64, n_fft=512, sr=SR, fmax=8000):
    h = lambda f: 2595 * np.log10(1 + f / 700); inv = lambda m: 700 * (10 ** (m / 2595) - 1)
    p = inv(np.linspace(h(0), h(fmax), n_mels + 2)); f = np.linspace(0, sr / 2, n_fft // 2 + 1)
    return np.maximum(0, np.minimum((f[None] - p[:-2, None]) / (p[1:-1, None] - p[:-2, None]), (p[2:, None] - f[None]) / (p[2:, None] - p[1:-1, None])))


def feats(x):
    x = np.pad(x, 256, mode="reflect"); w = np.hanning(513)[:-1]; n = 1 + (len(x) - 512) // 160
    S = np.abs(np.fft.rfft(np.stack([x[i * 160:i * 160 + 512] * w for i in range(n)]), axis=1)) ** 2
    d = 10 * np.log10(np.maximum(S @ _mel().T, 1e-10)); return np.maximum(d, d.max() - 120).T.astype("f")


def tag(x, model_dir, win=10):
    """Probability of every sound class for each 10 second window."""
    import onnxruntime as ort
    so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count() or 2
    s = ort.InferenceSession(os.path.join(model_dir, "model.int8.onnx"), so, providers=["CPUExecutionProvider"])
    names = [r["display_name"] for r in csv.DictReader(open(os.path.join(model_dir, "class_labels_indices.csv"), encoding="utf8"))]
    out = []
    for a in range(0, max(1, len(x) - 3 * SR), win * SR):
        c = x[a:a + win * SR]
        if len(c) < win * SR: c = np.pad(c, (0, win * SR - len(c)))
        c = c / (np.abs(c).max() + 1e-6) * .7
        out.append(s.run(None, {"feats": feats(c)[None]})[0][0])
    return np.array(out), names


# class -> words a music maker understands, and the level at which we believe it
INST = {"Tabla": ("tabla", .06), "Sitar": ("sitar", .08), "Flute": ("bansuri bamboo flute", .06), "Harmonium": ("harmonium", .05), "Accordion": ("harmonium or accordion", .05), "Harmonica": ("harmonica", .08),
        "Violin, fiddle": ("violin", .07), "String section": ("string section", .06), "Bowed string instrument": ("bowed strings", .08), "Cello": ("cello", .08), "Acoustic guitar": ("acoustic guitar", .08), "Electric guitar": ("electric guitar", .10),
        "Steel guitar, slide guitar": ("slide guitar", .10), "Bass guitar": ("bass guitar", .08), "Mandolin": ("mandolin or dotara", .06), "Banjo": ("dotara style plucked lute", .10), "Zither": ("santoor", .08), "Piano": ("piano", .10), "Electric piano": ("electric piano", .08),
        "Keyboard (musical)": ("keyboard", .12), "Synthesizer": ("synth pads", .10), "Organ": ("organ", .10), "Drum kit": ("drum kit", .10), "Drum machine": ("programmed drums", .08), "Drum": ("hand drums", .15), "Percussion": ("dholak and hand percussion", .10), "Tambourine": ("tambourine", .06),
        "Maraca": ("shaker", .08), "Cowbell": ("manjira bells", .10), "Jingle bell": ("ghungroo bells", .08), "Bell": ("small bells", .12), "Marimba, xylophone": ("marimba", .08), "Glockenspiel": ("glockenspiel", .08), "Saxophone": ("saxophone", .08), "Trumpet": ("trumpet", .08), "Clapping": ("hand claps", .10), "Harp": ("harp", .08), "Choir": ("backing choir", .08)}
STRUCK = {"Tabla", "Drum kit", "Drum machine", "Drum", "Percussion", "Tambourine", "Maraca", "Cowbell", "Jingle bell", "Clapping"}
GENRE = {"Music of Bollywood": ("film song", .05), "Music of Asia": ("South Asian", .06), "Carnatic music": ("Indian classical colour", .06), "Folk music": ("folk", .06), "Pop music": ("pop", .08), "Traditional music": ("traditional", .06), "Electronic music": ("electronic", .12), "Dance music": ("dance", .10), "Rock music": ("rock", .12),
         "Hip hop music": ("hip hop", .12), "Classical music": ("classical", .12), "Ambient music": ("ambient", .12), "Disco": ("disco", .10), "Reggae": ("reggae", .12), "Jazz": ("jazz", .12), "Soul music": ("soul", .12), "Wedding music": ("wedding song", .05), "Christian music": None}
MOOD = {"Happy music": ("joyful, playful", .05), "Sad music": ("sad, longing", .06), "Tender music": ("tender, romantic", .05), "Exciting music": ("energetic", .06), "Funny music": ("light-hearted", .08)}


def pitch(v, sr=SR):
    """Singer's notes by autocorrelation on the separated voice: (low, middle, high) in Hz, plus vibrato and glide."""
    from scipy.signal import resample_poly
    n, h = 1024, 160; P = []; r = []
    lo, hi = sr // 700, sr // 75
    for a in range(0, len(v) - n, h):
        f = v[a:a + n]; e = float(np.sqrt((f * f).mean())); r.append(e)
        F = np.fft.rfft(f - f.mean(), 2 * n); ac = np.fft.irfft(F * np.conj(F))[:n]
        ac = ac / (ac[0] + 1e-9) * n / (n - np.arange(n)); s = ac[lo:hi]; k = int(s.argmax())
        # earliest peak almost as good as the best one: avoids octave-down errors
        for q in range(1, k):
            if s[q] > .88 * s[k] and s[q] >= s[q - 1] and s[q] >= s[q + 1]: k = q; break
        P.append(sr / (k + lo) if s[k] > .55 else 0)
    P, r = np.array(P), np.array(r); ok = (P > 0) & (r > np.percentile(r, 90) * .25)
    if ok.sum() < 200: return None
    p = P[ok]; low, mid, high = np.percentile(p, [5, 50, 95])
    c = 1200 * np.log2(np.where(ok, P, np.nan) / mid); d = np.diff(c); d = d[np.isfinite(d) & (np.abs(d) < 150)]
    held, wob = 0, []
    run = []
    for x in list(c) + [np.nan]:
        if np.isfinite(x) and (not run or abs(x - run[-1]) < 60): run.append(x)
        else:
            if len(run) >= 35:
                z = np.array(run) - np.convolve(np.pad(run, 12, "edge"), np.ones(25) / 25, "valid"); held += len(run); wob.append(float(z.std()))
            run = [x] if np.isfinite(x) else []
    return dict(low=round(float(low)), mid=round(float(mid)), high=round(float(high)), glide=round(float(np.mean(np.abs(d) > 12)), 2), vibrato=round(float(np.median(wob)), 1) if wob else 0, held=round(float(held / max(1, ok.sum())), 2), sung=round(float(ok.mean()), 2))


def note(hz):
    m = int(round(69 + 12 * np.log2(hz / 440))); return f"{B.NAMES[m % 12]}{m // 12 - 1}"


def study(path, model_dir, voice=None, music=None, info=None):
    y48 = B.load(path); o, t = B.onset(y48); bpm, taal, tri, quad = B.tempo(o, t); k = B.key(y48); from scipy.signal import resample_poly
    x = resample_poly(y48, 1, 3).astype("f"); P, names = tag(x, model_dir); ix = {n: i for i, n in enumerate(names)}
    top = lambda n: float(np.percentile(P[:, ix[n]], 85)) if n in ix else 0
    def pick(T): return sorted([dict(word=w[0], label=n, level=round(top(n), 3)) for n, w in T.items() if w and n in ix and top(n) > w[1]], key=lambda q: -q["level"])
    # A full mix hides its instruments behind "music". Take the singer out, split notes from strokes, and listen to each part.
    import warp
    m = resample_poly(B.load(music), 1, 3).astype("f") if music else x
    notes, strokes = warp.hpss(m[:, None], 1024, 256); lev = {}
    for part, on in ((m, None), (notes[:, 0], False), (strokes[:, 0], True)):
        if np.sqrt((part ** 2).mean()) < 1e-4: continue
        Q, _ = tag(part, model_dir)
        for n in INST:
            if n in ix and (on is None or on == (n in STRUCK)): lev[n] = max(lev.get(n, 0), float(np.percentile(Q[:, ix[n]], 90)))
    inst = []; seen = set()
    for n, q in sorted(lev.items(), key=lambda q: -q[1] * (3 if q[0] in STRUCK else 1)):
        if q > (.02 if n in STRUCK else .08) and INST[n][0] not in seen: seen.add(INST[n][0]); inst.append(dict(word=INST[n][0], label=n, level=round(q, 3), struck=n in STRUCK))
    v = None
    if voice is not None:
        vv = resample_poly(B.load(voice), 1, 3).astype("f"); on = np.sqrt((vv ** 2).mean()) > .12 * np.sqrt((x ** 2).mean())
        if on:
            v = pitch(vv); PV, _ = tag(vv, model_dir); g = lambda n: float(np.percentile(PV[:, ix[n]], 75))
            if v: v.update(male=round(g("Male singing"), 3), female=round(g("Female singing"), 3), child=round(g("Child singing"), 3))
    # loudness curve -> sections of the arrangement
    h = SR * 4; e = np.array([np.sqrt((x[i:i + h] ** 2).mean()) for i in range(0, len(x) - h, h)]); e = e / (np.percentile(e, 90) + 1e-9)
    curve = [dict(at=int(i * 4), level=round(float(q), 2)) for i, q in enumerate(e)]
    S = np.abs(np.fft.rfft(x[:len(x) // SR * SR].reshape(-1, SR), axis=1)); f = np.fft.rfftfreq(SR, 1 / SR); bright = float((S * f).sum() / S.sum())
    return dict(info=info or {}, seconds=round(len(y48) / 48000, 1), bpm=round(bpm, 1), taal=taal, taal_confidence=round(abs(tri - quad) / (tri + quad + 1e-9), 2), key=k, instruments=inst[:10], genre=pick(GENRE)[:5], mood=pick(MOOD)[:3], singer=v, brightness_hz=round(bright), intro_level=round(float(e[:3].mean()), 2) if len(e) > 3 else 1, dynamics=round(float(np.std(e)), 2), curve=curve)


def singer_words(v):
    if not v: return "instrumental, no vocals", "Instrumental"
    # pitch and the tagger must agree; between 165 and 205 Hz both are possible
    sex = "male" if v["mid"] < 165 else "female" if v["mid"] > 230 else ("female" if v["female"] > v["male"] * 1.2 else "male" if v["male"] > v["female"] * 1.2 else "")
    reg = {"male": "warm baritone" if v["mid"] < 150 else "expressive tenor", "female": "warm alto" if v["mid"] < 260 else "sweet soprano"}.get(sex, "warm")
    st = []
    if v["glide"] > .30: st.append("South Asian meend glides and light murki ornaments")
    if v["vibrato"] > 14: st.append("gentle vibrato on long notes")
    if v["held"] > .35: st.append("long legato phrases")
    elif v["held"] < .15: st.append("short rhythmic phrases")
    return f"{(sex + ' ') if sex else ''}{reg} lead vocal, " + (", ".join(st) if st else "clear natural delivery"), sex or "unsure"


def write(d, language="Bangla", theme="", lyrics=None, extra=None):
    """The prompts. extra: facts a person or web search added, e.g. {'genre': [...], 'instruments': [...], 'era': '2000s'}."""
    x = extra or {}; T = {"keherwa": "keherwa taal groove, 8-beat cycle, 4/4", "dadra": "dadra taal groove, 6-beat cycle, lilting 6/8"}[d["taal"]]
    heard = d["instruments"]; mel = [i["word"] for i in heard if not i["struck"]][:4]; dr = [i["word"] for i in heard if i["struck"]][:2]
    desi = any(g["label"] in ("Music of Bollywood", "Music of Asia", "Carnatic music") for g in d["genre"]) or language in ("Bangla", "Hindi", "Urdu", "Nepali", "Assamese")
    if desi and "tabla" not in dr: dr = ["dholak and tabla"] + [w for w in dr if "dholak" not in w and w != "hand drums"]      # from the taal, the tagger rarely names them inside a mix
    inst = list(dict.fromkeys(x.get("instruments", []) + mel + dr))[:8]
    gen = list(dict.fromkeys(x.get("genre", []) + ([f"{language} " + " ".join(dict.fromkeys(g["word"] for g in sorted(d["genre"][:2], key=lambda g: g["word"] != "folk")))] if d["genre"] else [f"{language} song"])))[:2]
    mood = ", ".join(x.get("mood", []) or [m["word"] for m in d["mood"]] or (["tender, romantic"] if d["key"]["mode"] == "minor" else ["warm, bright"]))
    who, sex = singer_words(d["singer"]); who = x.get("singer", who); prod = x.get("production", ("bright clean" if d["brightness_hz"] > 2600 else "warm analog-style") + " mix, voice in front" if d["singer"] else "clean mix, melody in front")
    key = f"{d['key']['tonic']} {d['key']['mode']}"
    parts = [", ".join(gen), x.get("era", ""), mood, f"{round(d['bpm'])} BPM", T, key, ", ".join(inst), who, f"sung in {language}" if d["singer"] else "", prod]
    style = ", ".join(p for p in parts if p)
    while len(style) > 980 and len(inst) > 2: inst.pop(); parts[6] = ", ".join(inst); style = ", ".join(p for p in parts if p)
    short = ", ".join(p for p in [gen[0], mood.split(",")[0], f"{round(d['bpm'])} BPM", d["taal"] + (" 6/8" if d["taal"] == "dadra" else " 4/4"), key, ", ".join(inst[:3]), "" if not d["singer"] else f"{sex} vocal"] if p)[:200]
    have = " ".join(inst); no = [n for n in ("EDM drop", "trap hi-hats", "heavy distorted guitar", "rap", "autotune") if n.split()[0] not in have]
    intro = f"[Intro: {inst[0] if inst else 'melody'} solo, soft]" if d["intro_level"] < .75 else f"[Intro: full band, {inst[0] if inst else 'melody'} lead]"
    solo = inst[1] if len(inst) > 1 else (inst[0] if inst else "melody")
    if not d["singer"] and not lyrics: L = "\n\n".join(["[Instrumental]", intro, "[Main Theme]", f"[Interlude: {solo} solo]", "[Main Theme, fuller]", "[Outro: slow fade]"])
    else: L = lyrics or "\n\n".join([intro, "[Mukhra / Chorus]\n(your hook, 4 short lines)", "[Verse 1 / Antara]\n(4 lines)", "[Chorus]", f"[Instrumental Break: {solo}]", "[Verse 2 / Antara]\n(4 lines)", "[Chorus, fuller]", "[Outro: repeat last line, fade]"])
    plain = f"Create an original {gen[0]} {('' if gen[0].endswith('song') else 'song') if d['singer'] else 'instrumental'}{(' about ' + theme) if theme else ''}. Tempo {round(d['bpm'])} BPM with a {T}, in {key}. Mood: {mood}. Instruments: {', '.join(inst)}. " + (f"Singer: {who}, in {language}. " if d["singer"] else "") + f"Sound: {prod}. Structure: intro, hook, verse, hook, {solo} break, verse, hook, soft ending. New melody and new words. Avoid: {', '.join(no)}."
    plain = plain.replace(" .", ".").replace("  ", " ")
    return dict(suno_style=style, suno_style_old_models=short, suno_exclude=", ".join(no), suno_lyrics_box=L, mozart=plain)


def report(d, p):
    k = d["key"]; v = d["singer"]; I = d["info"]
    L = ["# Music prompt", "", f"Source: {I.get('title') or 'your file'}", "", "## Copy into Suno", "", "Open Suno, choose **Custom**.", "", f"**Styles box** ({len(p['suno_style'])} of 1000 characters)", "```", p["suno_style"], "```", "**Exclude Styles box**", "```", p["suno_exclude"], "```", "**Lyrics box**", "```", p["suno_lyrics_box"], "```",
         f"**Styles box for old Suno models, v4 and older** ({len(p['suno_style_old_models'])} of 200)", "```", p["suno_style_old_models"], "```", "", "## Copy into Mozart AI (or any one-box music maker)", "```", p["mozart"], "```", "", "## What was heard", "", "| | |", "|---|---|", f"| Loy | {d['bpm']} BPM |", f"| Taal | {d['taal']} family, confidence {d['taal_confidence']} |", f"| Scale | {k['tonic']} {k['mode']} (also possible: {k['next']}) |"]
    if d["instruments"]: L.append("| Instruments | " + ", ".join(f"{i['word']} ({i['level']})" for i in d["instruments"]) + " |")
    if d["genre"]: L.append("| Style | " + ", ".join(f"{i['word']} ({i['level']})" for i in d["genre"]) + " |")
    if d["mood"]: L.append("| Mood | " + ", ".join(f"{i['word']} ({i['level']})" for i in d["mood"]) + " |")
    if v: L += [f"| Singer | middle {v['mid']} Hz ({note(v['mid'])}), range {note(v['low'])} to {note(v['high'])} |", f"| Singing | glide {v['glide']}, vibrato {v['vibrato']} cents, held notes {v['held']} |"]
    else: L.append("| Singer | none heard |")
    L += ["", "Dholak and tabla are added from the taal, because they hide inside a full mix.", "Numbers beside instruments show how sure the listener is, 0 to 1. Low numbers are guesses: play the song and correct them.", "The prompt describes a sound. It names no artist and copies no words or tune, so what you make is your own song."]
    return "\n".join(L) + "\n"
