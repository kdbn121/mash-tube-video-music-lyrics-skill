#!/usr/bin/env python3
"""The Dol Dol style: modern painted couples as living pictures, golden brush title, lyrics that fill with gold. MASHWOOD CREATIONS, MIT

  doldol.py doctor                                     what is installed, what is missing
  doldol.py setup [--voice]                            download the free models once (picture models 280 MB, --voice adds 700 MB for timing by ear)
  doldol.py new P --song song.mp3 --title "..." [--lyrics L.srt] [--credit "..."] [--logo LOGO.png] [--brand "NAME"]
  doldol.py time P [--times times.txt]                 word times: by ear from a song with a singer, or from measured times
  doldol.py prompts P                                  ready picture prompts from P/plan.json
  doldol.py story P                                    storyboard as P/shots.txt, easy to edit
  doldol.py look P --at 5,60,120 [--tall]              one sheet of stills
  doldol.py check P                                    finds problems before and after filming
  doldol.py film P [--short]                           the finished video (--short: the best minute for phones)
  doldol.py redo P --only 0,12 [--only 340,365]        films only these seconds again and joins them in
  doldol.py cover P --at 62                            thumbnail 1280x720"""
import argparse, base64, json, math, os, re, shutil, subprocess, sys, tarfile, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
HOME = os.environ.get("MASHTUBE_HOME", os.path.join(os.path.expanduser("~"), ".mashtube")); GH = "https://github.com/"
ASR = os.path.join(HOME, "sherpa-onnx-omnilingual-asr-1600-languages-300M-ctc-int8-2025-11-12"); VOC = os.path.join(HOME, "Kim_Vocal_2.onnx")
PIC = dict(depth=os.path.join(HOME, "depth_anything_v2_vits.onnx"), cut=os.path.join(HOME, "isnet-anime.onnx"), face=os.path.join(HOME, "face_detection_yunet_2023mar.onnx"))
URL = {PIC["depth"]: GH + "fabio-sim/Depth-Anything-ONNX/releases/download/v2.0.0/depth_anything_v2_vits.onnx", PIC["cut"]: GH + "danielgatis/rembg/releases/download/v0.0.0/isnet-anime.onnx",
       PIC["face"]: "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"}
VURL = {VOC: GH + "TRvlvr/model_repo/releases/download/all_public_uvr_models/Kim_Vocal_2.onnx", ASR: GH + f"k2-fsa/sherpa-onnx/releases/download/asr-models/{os.path.basename(ASR)}.tar.bz2"}
BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"); EXT = (".jpg", ".jpeg", ".png", ".webp"); SIZES = ("wide", "medium", "close", "hero")
FX = {"motes", "stars", "fireflies", "rain", "petalsSoft", "birds", "spark"}


def say(*a): print(*a, flush=True)
def stop(m): sys.exit("STOP: " + m)
def load(p): return json.load(open(p, encoding="utf-8-sig"))
def save(x, p): json.dump(x, open(p, "w", encoding="utf8"), ensure_ascii=False, indent=1)
def rel(*p): return os.path.join(HERE, "..", *p)
def ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)


def doctor():
    ok = True
    for t in ("ffmpeg", "ffprobe"): h = shutil.which(t); ok &= bool(h); say("ok     " if h else "MISSING", t)
    for m, n in (("numpy", "numpy"), ("scipy", "scipy"), ("cv2", "opencv-python"), ("soundfile", "soundfile"), ("onnxruntime", "onnxruntime"), ("playwright", "playwright"), ("PIL", "pillow")):
        try: __import__(m); say("ok      python", m)
        except ImportError: ok = False; say("MISSING python", m, "-> pip install", n)
    for p in URL: h = os.path.exists(p); ok &= h; say("ok     " if h else "MISSING", "model", os.path.basename(p), "" if h else "-> doldol.py setup")
    for p in VURL: say("ok     " if os.path.exists(p) else "extra  ", "voice model", os.path.basename(p), "" if os.path.exists(p) else "-> doldol.py setup --voice (only to time words by ear)")
    say("READY" if ok else "NOT READY: install what is marked MISSING."); return 0 if ok else 1


def setup(voice):
    os.makedirs(HOME, exist_ok=True)
    for p, u in {**URL, **(VURL if voice else {})}.items():
        if os.path.exists(p): continue
        say("downloading", os.path.basename(p)); t = p + ".part"
        with urllib.request.urlopen(u) as r, open(t, "wb") as f: shutil.copyfileobj(r, f, 1 << 20)
        if u.endswith(".bz2"):
            with tarfile.open(t) as z: z.extractall(HOME, filter="data")
            os.remove(t)
        else: os.replace(t, p)
    say("models are in", HOME)


def new(P, a):
    import beats as B
    if not a.song or not a.title: stop('give --song and --title')
    os.makedirs(P + "/pictures", exist_ok=True); ff("-i", a.song, "-map", "0:a:0", "-ar", "44100", "-ac", "2", P + "/song.wav")
    if a.lyrics: shutil.copy(a.lyrics, P + "/lyrics" + os.path.splitext(a.lyrics)[1].lower())
    if a.logo: import logo; logo.clean(a.logo, P + "/logo.png")
    m = B.analyse(P + "/song.wav"); k = m["key"]; t = next((q["bn"] for q in B.taals()["taals"] if q["id"] == m["taal"]), m["taal"])
    save(dict(title=a.title, subtitle=a.subtitle, facts=f"লয় {str(round(m['bpm'])).translate(BN)} BPM  •  তাল {t}  •  স্কেল {k['tonic']} {'মাইনর' if k['mode'] == 'minor' else 'মেজর'}", credit=a.credit, brand=a.brand, thanks="ধন্যবাদ", cta="লাইক  •  শেয়ার  •  সাবস্ক্রাইব",
              seconds=m["seconds"], bpm=m["bpm"], first=m["beats"][0], taal=m["taal"], key=k), P + "/project.json")
    if not os.path.exists(P + "/plan.json"): shutil.copy(rel("scenes", "plan-sample.json"), P + "/plan.json")
    say(f"{m['bpm']} BPM, {m['taal']}, {k['tonic']} {k['mode']} (sure: {k['confidence']}). Correct them in {P}/project.json if you hear it differently.\nNext: time, then write {P}/plan.json from the lyrics.")


def times_file(path):
    """One line of the song per row: the words, then | and the start of every word, then e and the end of the line. A word that is not held to the next one gets its own end the same way.
       আমার গান | 51.84 52.86 e55.10"""
    out = []
    for n, row in enumerate(open(path, encoding="utf-8-sig"), 1):
        if not row.strip() or row.lstrip().startswith("#"): continue
        if "|" not in row: stop(f"{path} row {n}: no | between words and times")
        text, t = row.rsplit("|", 1); words = text.split(); W = []
        for q in t.split():
            if q[0] == "e": W[-1]["end"] = float(q[1:]); continue
            if W and "end" not in W[-1]: W[-1]["end"] = float(q)
            W.append(dict(start=float(q)))
        if len(W) != len(words): stop(f"{path} row {n}: {len(words)} words but {len(W)} times")
        if "end" not in W[-1]: stop(f"{path} row {n}: the last word needs its end, like e55.10")
        for w, q in zip(words, W): q.update(text=w, score=1)
        out.append(dict(text=" ".join(words), start=W[0]["start"], end=W[-1]["end"], score=1, words=W))
    return out


def timing(P, times):
    import srtengine as E
    if times: L = times_file(times)
    else:
        f = next((P + "/lyrics" + e for e in (".srt", ".vtt", ".txt") if os.path.exists(P + "/lyrics" + e)), None) or stop("no lyrics in the project. Give --lyrics with new, or --times")
        if not os.path.exists(ASR) or not os.path.exists(VOC): stop("timing by ear needs the voice models: doldol.py setup --voice")
        import separate, numpy as np
        if not os.path.exists(P + "/voice.wav"): separate.split(P + "/song.wav", VOC, P + "/voice.wav", P + "/music.wav", say)
        v = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", P + "/voice.wav", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, "f4").copy()
        text = [l["text"] for l in E.read_srt(f)] if not f.endswith(".txt") else E.read_lyrics(f); text = [t for t in text if not re.fullmatch(r"[\[(♪].*", t)]
        lp, tok = E.emissions(v, ASR, E.guess_lang(" ".join(text))); heard = len(E.greedy(lp, tok)); need = sum(len(t.split()) for t in text)
        if heard < need * .25: stop(f"only {heard} words heard for {need} in the lyrics: this is a karaoke track without a lead singer. Do not guess. Follow references/timing.md and come back with --times")
        rep = {}; L = E.verify(v, E.align(v, text, ASR, report=rep), ASR, report=rep)
        for c in rep.get("changed", []): say(f"  at {c['at']} s the singer sings something else than the file")
    for a, b in zip(L, L[1:]):
        if b["start"] < a["end"] - .001: stop(f"lines overlap at {b['start']} s")
    for l in L:
        for w in l["words"]:
            if w["end"] - w["start"] < .08: stop(f"a word at {w['start']} s has no length")
    save(L, P + "/lines.json"); [getattr(E, "write_" + k)(L, P + "/lyrics-synced." + k) for k in ("srt", "vtt", "lrc")]; say(f"{len(L)} lines, {sum(len(l['words']) for l in L)} words, {L[0]['start']} to {L[-1]['end']} s")


def plan(P):
    p = load(P + "/plan.json"); S = p.get("scenes") or stop("plan.json has no scenes")
    for n, s in S.items():
        if not re.fullmatch(r"[a-z0-9-]+", n): stop(f'scene "{n}": use small English letters, it becomes the file name')
        for w in s.get("who", []):
            if w not in p["people"]: stop(f'scene {n}: nobody called "{w}" in people')
        if not s.get("feel"): stop(f"scene {n}: write what the people feel, in your own words")
        bad = set(s.get("fx", [])) - FX
        if bad: stop(f"scene {n}: unknown effect {', '.join(bad)}. Use " + ", ".join(sorted(FX)))
    return p


def prompts(P):
    p = plan(P); H = load(rel("scenes", "house.json")); out = ["# Pictures to make", "", f"Save each one as `{P}/pictures/NAME.jpg`. Make them all in one chat of one image maker, so the faces stay the same. With a sample picture: attach it to the first message only, as style.", ""]
    for i, (n, s) in enumerate(p["scenes"].items()):
        who = s.get("who", []); hidden = s.get("back"); have = any(os.path.exists(f"{P}/pictures/{n}{e}") for e in EXT)
        cast = " ".join(f"{w.upper()}: {p['people'][w]}." for w in (p["people"] if i == 0 else who)); look = "" if hidden or not (who or i == 0) else f" {H['people']}."
        t = f"Wide 16:9 picture. {H['style']}. {cast}{look} Scene: {s['what']}. Feeling: {s['feel']}. {'Seen from behind or far away, no faces. ' if hidden else 'No people. ' if not who else 'Faces in the upper half, clearly lit from the front. '}{H['room']}. No text, no letters, no border. {H['never'] if who else ''}"
        out += [f"## {n}{'  (ready)' if have else ''}", "```", t.strip(), "```", ""]
    open(P + "/pictures_to_make.md", "w", encoding="utf8").write("\n".join(out)); say("ready:", P + "/pictures_to_make.md"); return p


def pictures(P): return {os.path.splitext(f)[0]: f"{P}/pictures/{f}" for f in sorted(os.listdir(P + "/pictures")) if f.lower().endswith(EXT)}


def story(P):
    """A first storyboard: the scene that plan.json gives a line, music breaks from the scenes with rest, never the same twice in a row."""
    p, L, m, have = plan(P), load(P + "/lines.json"), load(P + "/project.json"), pictures(P); S = {n: s for n, s in p["scenes"].items() if n in have} or stop("no pictures yet, see pictures_to_make.md")
    D = m["seconds"]; bar = 240 / m["bpm"]; rest = [n for n, s in S.items() if s.get("rest")] or list(S); used = {}; shots = []; ri = 0; order = ["wide", "medium", "wide", "close"]
    def add(t, n):
        if shots and t - shots[-1][0] < 1.5: return
        shots.append([round(t, 2), n, order[len(shots) % 4]]); used[n] = used.get(n, 0) + 1
    def pause(a, b):
        nonlocal ri
        k = max(1, round((b - a) / 7.5))
        for i in range(k):
            t = a + (b - a) * i / k; t = t if i == 0 else m["first"] + round((t - m["first"]) / bar) * bar
            n = next((rest[(ri + j) % len(rest)] for j in range(len(rest)) if not shots or rest[(ri + j) % len(rest)] != shots[-1][1]), rest[0]); ri = rest.index(n) + 1; add(t, n)
    op = p.get("opening") if p.get("opening") in S else rest[0]; add(0, op); te = opening(L); t = max(te + 2, 0)
    if L[0]["start"] - t > 4: pause(t, L[0]["start"] - .2)
    for i, l in enumerate(L):
        tags = [n for n, s in S.items() if i + 1 in s.get("lines", [])] or [n for n, s in S.items() if any(w in l["text"] for w in s.get("words", []))] or list(S)
        n = min(tags, key=lambda q: (q == shots[-1][1], used.get(q, 0))); 
        if n == shots[-1][1]: n = min((q for q in S if q != n), key=lambda q: used.get(q, 0), default=n)
        add(l["start"] - .15, n); e = L[i + 1]["start"] if i + 1 < len(L) else D
        if e - l["end"] > 5: pause(l["end"] + 1, (e - .2) if i + 1 < len(L) else D - ending(L, D) - .5)
    add(D - ending(L, D) - .5, op)
    faces = [s for s in shots if S[s[1]].get("who") and not S[s[1]].get("back") and s[0] > D * .5]; (faces[len(faces) // 2] if faces else shots[-1])[2] = "hero"
    with open(P + "/shots.txt", "w", encoding="utf8") as f:
        f.write("# start  picture  size (wide medium close hero). Change anything. Lyrics stand beside it only for you.\n")
        for t, n, z in shots: l = next((x["text"] for x in L if x["start"] - .3 <= t < x["end"]), ""); f.write(f"{t:8.2f}  {n:14s} {z:7s} # {l}\n")
    say(f"{len(shots)} shots, {len(used)} pictures: {P}/shots.txt")


def opening(L): return round(min(9.0, max(3.0, L[0]["start"] - 2)), 2)                    # the golden title, gone before the singing
def ending(L, D): return round(max(2.5, min(9.0, D - L[-1]["end"] - 1)), 2)                 # the thank-you waits for the last word


def ready(P, tall=False):
    import living
    m, p, L, have = load(P + "/project.json"), plan(P), load(P + "/lines.json"), pictures(P); D = m["seconds"]; sh = []; v = {}
    for r in open(P + "/shots.txt", encoding="utf-8-sig"):
        r = r.split("#")[0].split()
        if not r: continue
        t, n, z = float(r[0]), r[1], r[2] if len(r) > 2 else "wide"
        if n not in have: stop(f"shots.txt: no picture called {n} in {P}/pictures")
        if z not in SIZES: stop(f"shots.txt at {t}: size must be " + ", ".join(SIZES))
        v[n] = v.get(n, 0) + 1; sh.append(dict(scene=n, picture=n, start=t, size=z, mood="night", v=v[n] - 1, fx=p["scenes"].get(n, {}).get("fx") or ["motes"]))
    sh[0]["start"] = 0
    for a, b in zip(sh, sh[1:]):
        if b["start"] <= a["start"]: stop(f"shots.txt: {b['start']} s comes after {a['start']} s")
        a["end"] = b["start"]
    sh[-1]["end"] = D; info = {}
    for n in dict.fromkeys(s["picture"] for s in sh): q = p["scenes"].get(n, {}); info[n] = living.prepare(have[n], P + "/pictures/_ready", PIC, flat=bool(q.get("back")) or not q.get("who", ["?"]))
    S = dict(title=m["title"], subtitle=m["subtitle"], facts=m["facts"], credit=m.get("credit", ""), brand=m["brand"], thanks=m["thanks"], cta=m["cta"], interlude=m.get("interlude", "♪ মিউজিক ♪"), thumbText=m.get("thumbText") or f"{m['subtitle']}  •  গানের কথা সহ", duration=D, titleEnd=opening(L), outro=ending(L, D),
             beat=60 / m["bpm"], first=m["first"], style=dict(font="BD"), lines=L, shots=sh, look="none", format="tall" if tall else "wide", sound=None, logo=None)
    S["pictures"] = {n: living.pack(i, P + "/pictures/_ready") for n, i in info.items()}
    if os.path.exists(P + "/logo.png"): S["logo"] = "data:image/png;base64," + base64.b64encode(open(P + "/logo.png", "rb").read()).decode()
    return S


def name(P): return "".join(c if c.isalnum() or c in " ._-" or 0x980 <= ord(c) <= 0x9ff else " " for c in load(P + "/project.json").get("file") or os.path.basename(os.path.abspath(P))).strip()


def sound(P):
    """The user's own sound, only turned up or down as a whole: -14 LUFS when the peaks allow it, never pressed."""
    t = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", P + "/song.wav", "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"], capture_output=True, text=True).stderr; i = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", t)[-1]); k = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", t)[-1]); g = round(min(-14 - i, -1 - k), 2)
    ff("-i", P + "/song.wav", "-af", f"volume={g}dB", "-c:a", "aac", "-b:a", "320k", P + "/sound.m4a"); say(f"sound {i} LUFS, changed by {g} dB")


def join(P, out):
    m = load(P + "/project.json"); sound(P)
    ff("-i", P + "/film.mp4", "-i", P + "/sound.m4a", "-i", P + "/lyrics-synced.srt", "-map", "0:v", "-map", "1:a", "-map", "2:s", "-c:v", "copy", "-c:a", "copy", "-c:s", "mov_text", "-metadata:s:s:0", "language=" + m.get("language", "ben"), "-metadata", "title=" + m["title"], "-metadata", "artist=" + m["brand"], "-movflags", "+faststart", out)
    import check; i, bad = check.film(out); say(i, "\n" + check.report(bad)); check.sheet(out, P + "/check.jpg"); say("done:", out)


def film(P, short, part):
    import render, check, sound as snd
    S = ready(P, short); bad = check.plan(S); say(check.report(bad))
    if any(b["level"] == "fix" for b in bad): stop("change the FIX lines in shots.txt first")
    if short:
        S["clip"] = [float(x) for x in part.split(",")] if part else list(snd.best_part(S["lines"], P + "/song.wav", 58, S["beat"])); render.film(S, P + "/short.mp4", 30); o = f"{P}/{name(P)} - Short.mp4"; sound(P); render.mux(P + "/short.mp4", P + "/sound.m4a", o, clip=S["clip"]); return say("done:", o)
    render.film(S, P + "/film.mp4", 30); join(P, f"{P}/{name(P)} - Karaoke.mp4")


def redo(P, only):
    """New title, one new picture: film only those seconds. The rest of film.mp4 stays, bit for bit."""
    import render
    S = ready(P); D = S["duration"]; old = P + "/film.mp4"; cuts = sorted((math.floor(float(a) / 2) * 2, min(D, math.ceil(float(b) / 2) * 2)) for a, b in (o.split(",") for o in only)); t = 0; F = []
    os.path.exists(old) or stop("nothing filmed yet, use film")
    def keep(a, b):
        if b - a > .01: f = f"{P}/keep{len(F)}.mp4"; ff("-ss", a + (.01 if a else 0), "-i", old, "-frames:v", round((b - a) * 30), "-c", "copy", "-avoid_negative_ts", "make_zero", f); F.append(f)          # every 2 s starts with a full picture, so a copy is exact
    for i, (a, b) in enumerate(cuts):
        if a < t: stop("the parts overlap")
        keep(t, a); f = f"{P}/new{i}.mp4"; S["span"] = [a, b]; render.film(S, f, 30); F.append(f); t = b
    keep(t, D); open(P + "/join.txt", "w").writelines(f"file '{os.path.abspath(f)}'\n" for f in F); ff("-f", "concat", "-safe", "0", "-i", P + "/join.txt", "-c", "copy", P + "/film2.mp4")
    c = lambda f: int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip().strip(","))
    if c(P + "/film2.mp4") != c(old): stop(f"joined film has {c(P + '/film2.mp4')} pictures, before {c(old)}. film.mp4 was not touched")
    os.replace(P + "/film2.mp4", old); [os.remove(f) for f in F + [P + "/join.txt"]]; join(P, f"{P}/{name(P)} - Karaoke.mp4")


def main():
    a = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); a.add_argument("cmd", choices="doctor setup new time prompts story look check film redo cover".split()); a.add_argument("project", nargs="?")
    for k, d in (("song", None), ("lyrics", None), ("title", None), ("subtitle", "কারাওকে"), ("credit", ""), ("brand", ""), ("logo", None), ("times", None), ("at", "5"), ("part", None)): a.add_argument("--" + k, default=d)
    a.add_argument("--only", action="append", default=[]); [a.add_argument("--" + k, action="store_true") for k in ("voice", "tall", "short")]; a = a.parse_args(); P = a.project
    if a.cmd == "doctor": sys.exit(doctor())
    if a.cmd == "setup": return setup(a.voice)
    if not P: stop("give the project folder")
    if a.cmd != "new" and not os.path.exists(P + "/project.json"): stop(f"{P} is no project yet: doldol.py new {P} --song ... --title ...")
    if a.cmd == "new": return new(P, a)
    if a.cmd == "time": return timing(P, a.times)
    if a.cmd == "prompts": prompts(P); return
    if a.cmd == "story": return story(P)
    if a.cmd == "film": return film(P, a.short, a.part)
    if a.cmd == "redo": return redo(P, a.only or stop("which seconds? --only 0,12"))
    import render, check
    if a.cmd == "check": S = ready(P); bad = check.plan(S); say(check.report(bad)); sys.exit(any(b["level"] == "fix" for b in bad))
    if a.cmd == "cover": S = ready(P); return say(render.stills(S, [float(a.at)], P, fn="thumb", name="Thumbnail.jpg")[0])
    T = [float(x) for x in a.at.split(",")]; F = render.stills(ready(P, a.tall), T, P, name="look-{:07.2f}.jpg"); import cv2, numpy as np
    w, h, c = (360, 640, 5) if a.tall else (960, 540, 2); I = [cv2.resize(cv2.imread(f), (w, h), interpolation=cv2.INTER_AREA) for f in F]; I += [I[0] * 0] * (-len(I) % c); cv2.imwrite(P + "/look.jpg", np.vstack([np.hstack(I[i:i + c]) for i in range(0, len(I), c)])); [os.remove(f) for f in F]; say("Look at", P + "/look.jpg")


if __name__ == "__main__": main()
