#!/usr/bin/env python3
"""MASH Tube Video Skill. One command: song + lyrics + reference link -> karaoke video. MASHWOOD CREATIONS

  python mashtube.py doctor                                  what is installed, what is missing
  python mashtube.py setup                                   download the models (once, about 1 GB)
  python mashtube.py ref   LINK_OR_FILE -p P                 loy, taal, scale, captions and look of a reference
  python mashtube.py srt   SONG [--lyrics L.txt] -p P        make .srt .vtt .lrc (no lyrics file = listen and write)
  python mashtube.py parts SONG -p P                         split it: main singer, backing vocals, chorus, music, bass, drums (setup --parts once)
  python mashtube.py match SONG --ref ref.json -p P          give the song the scale, loy and taal of the reference
  python mashtube.py tune  -p P --ref ref.json               live page: change loy, taal and scale while the song plays, save your choice
  python mashtube.py match SONG --choice P/choice.json -p P  make the song from the saved choice
  python mashtube.py story -p P --title "..."                build P/storyboard.json (edit it freely)
  python mashtube.py pictures -p P --style-image MY.jpg      list of character pictures to make, with ready prompts
  python mashtube.py prompt LINK_OR_FILE -p P                ready prompt for Suno, Mozart AI and others
  python mashtube.py stills -p P --at 5,60,120               look before rendering (--tall for the phone shape)
  python mashtube.py check  -p P                             quality check: the plan, the lyrics, the finished files
  python mashtube.py render -p P                             film it, add the sound
  python mashtube.py shorts -p P                             the strongest minute as 1080x1920 for Shorts, Reels, TikTok
  python mashtube.py pack   -p P                             thumbnail, title, chapters and tags, ready for YouTube
  python mashtube.py make  SONG --lyrics L.txt --ref LINK --title "..." -p P     all of the above

  python mashtube.py shot  list | read | new | stills | film   124 ready camera moves, titles and transitions (shot --help)
  python mashtube.py film  check | new | voice | look | make   a narrated story film on any subject (film --help)
  python mashtube.py movie new | check | jobs | sheet | cut    AI movie: real moving scenes from lyrics or an idea, free, on your own ComfyUI (movie --help)
  python mashtube.py join  OPENING.mp4 VIDEO.mp4 -o OUT.mp4    put an opening or ending on a finished video, subtitles move too
"""
import argparse, glob, json, os, shutil, subprocess, sys, tarfile, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HOME = os.environ.get("MASHTUBE_HOME", os.path.join(os.path.expanduser("~"), ".mashtube"))
VOC = os.path.join(HOME, "Kim_Vocal_2.onnx")
ASR_NAME = "sherpa-onnx-omnilingual-asr-1600-languages-300M-ctc-int8-2025-11-12"
ASR = os.path.join(HOME, ASR_NAME)
TAG_NAME = "sherpa-onnx-ced-base-audio-tagging-2024-04-19"; TAG = os.path.join(HOME, TAG_NAME)
PIC = dict(depth=os.path.join(HOME, "depth_anything_v2_vits.onnx"), cut=os.path.join(HOME, "isnet-anime.onnx"), face=os.path.join(HOME, "face_detection_yunet_2023mar.onnx"))
URLS = {TAG: f"https://github.com/k2-fsa/sherpa-onnx/releases/download/audio-tagging-models/{TAG_NAME}.tar.bz2",
        PIC["depth"]: "https://github.com/fabio-sim/Depth-Anything-ONNX/releases/download/v2.0.0/depth_anything_v2_vits.onnx",
        PIC["cut"]: "https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-anime.onnx",
        PIC["face"]: "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
        VOC: "https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/Kim_Vocal_2.onnx",
        ASR: f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{ASR_NAME}.tar.bz2"}
UVR = "https://github.com/TRvlvr/model_repo/releases/download/all_public_uvr_models/"
PARTS = dict(strong=os.path.join(HOME, "mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956.ckpt"), kara=os.path.join(HOME, "UVR_MDXNET_KARA_2.onnx"), drums=os.path.join(HOME, "kuielab_b_drums.onnx"), bass=os.path.join(HOME, "kuielab_b_bass.onnx"))
BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
SUR = {"C": "C", "C#": "C#", "D": "D", "D#": "D#", "E": "E", "F": "F", "F#": "F#", "G": "G", "G#": "G#", "A": "A", "A#": "A#", "B": "B"}


def say(*a): print(*a, flush=True)
def load(p): return json.load(open(p, encoding="utf8"))
def save(x, p): json.dump(x, open(p, "w", encoding="utf8"), ensure_ascii=False, indent=1)


def doctor():
    ok = True
    for t, why in (("ffmpeg", "sound and video"), ("rubberband", "scale and loy change (rubberband-cli)")):
        f = shutil.which(t); ok &= bool(f); say(("OK   " if f else "MISS ") + t, "-", why)
    for m in ("numpy", "scipy", "soundfile", "onnxruntime", "playwright", "yt_dlp", "cv2"):
        try: __import__(m); say("OK   python", m)
        except ImportError: ok = False; say("MISS python", m, "-> pip install -r requirements.txt")
    for p in URLS: e = os.path.exists(p); ok &= e; say(("OK   " if e else "MISS ") + "model", os.path.basename(p), "" if e else "-> mashtube.py setup")
    for m, why in (("skia", "story film"), ("uharfbuzz", "Bangla text in the story film")):
        try: __import__(m); say("OK   python", m)
        except ImportError: say("--   python", m, "- only for the", why, "-> pip install -r film/requirements.txt")
    for m, why in (("spylls", "Bangla dictionary check"), ("symspellpy", "Bangla spelling suggestions")):
        try: __import__(m); say("OK   python", m)
        except ImportError: say("--   python", m, "-", why)
    say("OK   Bangla word lists" if os.path.exists(os.path.expanduser("~/.mash/bangla/bn_fixed.dic")) else "--   Bangla word lists - mashtube.py setup downloads them (12 MB)")
    banks = glob.glob(os.path.expanduser("~/.mash/bangla/banks/*.txt")); say(("OK   Bangla word banks: " + ", ".join(os.path.basename(b)[:-4] for b in banks)) if banks else "--   Bangla word bank - optional: bangla_dict.py build DICTIONARY.pdf, or install WORDS.txt")
    say("OK   node" if shutil.which("npx") else "--   node", "- only for the ready shots (shot new, film)")
    say("\nReady." if ok else "\nFix the MISS lines first."); return ok


def setup(with_parts=False):
    os.makedirs(HOME, exist_ok=True)
    try: import bangla_check; bangla_check.fetch()          # Bangla word lists for the spelling check
    except Exception as e: say("Bangla word lists not downloaded:", e)
    try: import torch, audio_separator; strong = True
    except ImportError: strong = False
    extra = {PARTS[k]: UVR + os.path.basename(PARTS[k]) for k in (("strong" if strong else "kara"), "drums", "bass")} if with_parts else {}
    if with_parts and not strong: say("lighter voice model. For the strongest split first run: pip install torch audio-separator")
    for p, u in {**URLS, **extra}.items():
        if os.path.exists(p): continue
        say("downloading", os.path.basename(p)); t = p + ".part"
        with urllib.request.urlopen(u) as r, open(t, "wb") as f: shutil.copyfileobj(r, f, 1 << 20)
        if u.endswith(".bz2"):
            with tarfile.open(t) as z: z.extractall(HOME, filter="data")
            os.remove(t)
        else: os.replace(t, p)
    say("models are in", HOME)


def stems(song, P):
    import separate
    w = P + "/song.wav"
    if not os.path.exists(P + "/voice.wav"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", song, "-map", "0:a:0", "-ar", "44100", "-ac", "2", w], check=True)
        say("splitting singer and music"); separate.split(w, VOC, P + "/voice.wav", P + "/music.wav", say)


def do_parts(song, P):
    """Main singer, backing vocals, chorus, music, bass, drums."""
    import parts
    stems(song, P)
    if parts.ready(P): return say("parts are ready in", P + "/parts")
    miss = [k for k in ("drums", "bass") if not os.path.exists(PARTS[k])] + ([] if os.path.exists(PARTS["strong"]) or os.path.exists(PARTS["kara"]) else ["kara"])
    if miss: raise SystemExit("Models missing: run mashtube.py setup --parts")
    i = parts.split(P, PARTS, say); say(f"parts: {P}/parts   main singer by {i['main_singer']}\ngroup singing at: " + (", ".join(f"{a} to {b} s" for a, b in i["chorus"]) or "nowhere"))


def do_srt(song, lyrics, P, lang=None, check=True):
    import srtengine as E, numpy as np
    if lyrics and (lang or "bn") == "bn":
        try:
            n = {}
            for b in do_bangla(lyrics, P, quiet=True): n[b["level"]] = n.get(b["level"], 0) + 1
            if n: say("Bangla check of the lyrics:", ", ".join(f"{k} {v}" for k, v in n.items()), "- read", P + "/bangla_check.txt", "and tell the user every FIX and CHECK line")
        except Exception as e: say("Bangla check skipped:", e)
    stems(song, P); raw = subprocess.run(["ffmpeg", "-v", "error", "-i", P + "/voice.wav", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, "f4").copy(); rep = {}
    if lyrics and lyrics.lower().endswith((".srt", ".vtt")):
        L = E.read_srt(lyrics)  # the line times in the file are kept exactly
        try:  # place each word by ear inside the line's own time, so the marker follows the singer
            A = E.align(v, [l["text"] for l in L], ASR, lang, drop_unsung=False)
            n = 0
            for l, a in zip(L, A if len(A) == len(L) else []):
                aw = a.get("words") or []
                if len(aw) != len(l["words"]) or not a["end"] > a["start"] or abs(a["start"] - l["start"]) > 2.5: continue
                k = (l["end"] - l["start"]) / (a["end"] - a["start"]); f = lambda x: round(l["start"] + (x - a["start"]) * k, 3)
                l["words"] = [dict(w, start=f(x["start"]), end=f(x["end"])) for w, x in zip(l["words"], aw)]; n += 1
            rep["words_by_ear"] = n
        except Exception as e:
            rep["words_note"] = f"words spread by letters ({type(e).__name__})"
    elif lyrics:
        L = E.align(v, E.read_lyrics(lyrics), ASR, lang, report=rep)
        if check: L = E.verify(v, L, ASR, lang, report=rep)
    else: L = E.transcribe(v, ASR, lang or "bn"); rep["note"] = "written by ear: read it through and fix spelling, then run again with --lyrics"
    save(L, P + "/lines.json"); save(rep, P + "/srt_report.json"); E.write_srt(L, P + "/song.srt"); E.write_vtt(L, P + "/song.vtt"); E.write_lrc(L, P + "/song.lrc")
    weak = [l["text"] for l in L if l["score"] < 1 and l["score"] != 0]
    say(f"{len(L)} lines timed. Changed to match the singer: {len(rep.get('changed', []))}. Weak lines: {len(weak)}")
    for c in rep.get("changed", []): say(f"  at {c['at']}s the singer sings: {c['sung']}   (file said: {c['file']})")
    return L


def wanted(a, r, choice, keep_taal, sam):
    """What the song should become: a saved choice from the tuner, or a reference."""
    import match as M
    if choice:
        c = load(choice); own = c.get("taal", "own") == "own"
        return dict(bpm=c["bpm"], semitones=c["semitones"], key=dict(c["key"]), pc=c["key"]["pc"], taal=a["taal"] if own else c["taal"], reshape=not own, tabla=c.get("tabla", 0), sam=c.get("sam", sam), mix=c.get("mix"))
    keep = keep_taal or r["taal"] == a["taal"]; s = M.semitones(a["key"], r["key"]) if r.get("key") else 0
    pc = (a["key"]["pc"] + s) % 12; import beats as B
    return dict(bpm=r["bpm"], semitones=s, key=dict(tonic=B.NAMES[pc], mode=a["key"]["mode"], pc=pc), pc=pc, taal=a["taal"] if keep else r["taal"], reshape=not keep, tabla=0 if keep else .42, sam=sam)


def do_match(song, ref, P, keep_taal=False, choice=None):
    import beats as B, match as M, srtengine as E, numpy as np, soundfile as sf
    stems(song, P); a = load(P + "/song.json") if os.path.exists(P + "/song.json") else B.analyse(song); save(a, P + "/song.json")
    sam = M.find_sam(load(P + "/lines.json") if os.path.exists(P + "/lines.json") else [], a["beats"]); d = sf.info(P + "/song.wav").duration
    r = load(ref) if ref else {k: a[k] for k in ("bpm", "taal", "key")}; w = wanted(a, r, choice, keep_taal, sam)
    say(f"song      {a['bpm']} BPM  {a['taal']}  {a['key']['tonic']} {a['key']['mode']}\n{'choice   ' if choice else 'reference'} {w['bpm']} BPM  {w['taal']}  {w['key']['tonic']} {w['key']['mode']}")
    G = M.groups(P, w)
    if ref or choice: c = M.convert(G, a, w, P, d)
    else: c = dict(files={k: f for k, (f, _) in G.items()}, map=[(0, 0), (d, d)], lead=a["beats"][0])
    M.mix(c["files"], P, w, c["lead"])
    m = np.array(c["map"]); f = lambda x: round(float(np.interp(x, m[:, 0], m[:, 1])), 3)
    if os.path.exists(P + "/lines.json"):
        L = [dict(l, start=f(l["start"]), end=f(l["end"]), words=[dict(w, start=f(w["start"]), end=f(w["end"])) for w in l["words"]]) for l in load(P + "/lines.json")]
        save(L, P + "/lines_new.json"); E.write_srt(L, P + "/karaoke.srt"); E.write_vtt(L, P + "/karaoke.vtt"); E.write_lrc(L, P + "/karaoke.lrc")
    b = B.analyse(P + "/karaoke.wav"); b.pop("beats")
    save(dict(bpm=w["bpm"], taal=w["taal"], key=w["key"], first=c["lead"], sam=w["sam"], tabla=w["tabla"], semitones=w["semitones"], measured_after=b), P + "/match.json")
    say(f"result    {b['bpm']} BPM  pulse {b['taal']}  {b['key']['tonic']} {b['key']['mode']}   (moved {w['semitones']:+d} semitones)")


def do_story(P, title, subtitle, brand, thanks, images, credit=""):
    import story, beats as B, soundfile as sf
    m = load(P + "/match.json"); k = m["key"]
    facts = f"লয় {str(round(m['bpm'])).translate(BN)} BPM  •  তাল {next((t['bn'] for t in B.taals()['taals'] if t['id'] == m['taal']), m['taal'])}  •  স্কেল {k['tonic']} {'মাইনর' if k['mode'] == 'minor' else 'মেজর'}"
    pics = ["file://" + os.path.abspath(os.path.join(images, f)) for f in sorted(os.listdir(images)) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))] if images else None
    L = load(P + "/lines_new.json"); import sound
    save(dict(story.build(L, sf.info(P + "/karaoke.wav").duration, m["bpm"], m["first"], title, subtitle, facts, brand, thanks, images=pics, loud=sound.loud(P + "/singalong.wav", [(l["start"], l["end"]) for l in L])), credit=credit), P + "/storyboard.json")
    say("storyboard ready:", P + "/storyboard.json")


PACK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scenes", "pack")


def with_pictures(P, S):
    """Every shot is a living picture. Own pictures in P/pictures; without them the built-in picture set (semi-realistic,
    no drawn figures ever)."""
    import pictures
    F = P + "/pictures"
    if not pictures.found(F):
        F = PACK; say("No own pictures: using the built-in picture set. For your own characters run: mashtube.py pictures -p " + P)
    os.makedirs(P + "/pictures", exist_ok=True); S["pictures"], lent = pictures.attach(S, F, P + "/pictures/_ready", PIC); say(f"living pictures: {len(S['pictures'])}" + (". Borrowed for missing scenes: " + ", ".join(f"{a} uses {b}" for a, b in lent.items()) if lent else "")); return S


def do_pictures(P, style):
    import pictures
    F = P + "/pictures"; os.makedirs(F, exist_ok=True); need, miss = pictures.write_list(load(P + "/storyboard.json"), F, P + "/pictures_to_make.md")
    say(f"{len(need)} pictures needed, {len(need) - len(miss)} ready. Missing: {', '.join(miss) or 'none'}\nprompts: {P}/pictures_to_make.md" + (f"\nstyle picture to attach: {style}" if style else ""))


def do_prompt(src, P, lang, theme, lyrics, extra):
    import musicprompt as Q, tempfile
    names = {"bn": "Bangla", "hi": "Hindi", "en": "English", "ur": "Urdu", "ta": "Tamil", "ne": "Nepali", "as": "Assamese", "ar": "Arabic"}; tmp = None; info = {}
    if not os.path.exists(src):
        import reference; tmp = tempfile.mkdtemp(); src, info = reference.sound(src, tmp)
    try:
        import tempfile as T; w = T.mkdtemp(); stems(src, w)
        d = Q.study(src, TAG, w + "/voice.wav", w + "/music.wav", info or {"title": os.path.basename(src)}); shutil.rmtree(w, ignore_errors=True)
    finally:
        if tmp: shutil.rmtree(tmp, ignore_errors=True)
    p = Q.write(d, names.get(lang or "bn", lang or "Bangla"), theme, open(lyrics, encoding="utf-8-sig").read() if lyrics else None, load(extra) if extra else None)
    save(d, P + "/music_facts.json"); open(P + "/music_prompt.md", "w", encoding="utf8").write(Q.report(d, p)); say(Q.report(d, p)); say("saved", P + "/music_prompt.md")


def ready(P, look=None, tall=False, voice="karaoke", bars=False):
    """Storyboard + pictures + channel logo, ready to film. Sound bars only when asked."""
    import sound, base64
    S = load(P + "/storyboard.json"); mv = P + ("/movie/movie-tall.mp4" if tall and os.path.exists(P + "/movie/movie-tall.mp4") else "/movie/movie.mp4")
    if os.path.exists(mv): S.update(movie=os.path.abspath(mv), movie_key=os.path.getmtime(mv), pictures={}); say("background: your own film", mv)
    else: S = with_pictures(P, S)
    S["sound"] = sound.bars(f"{P}/{voice}.wav") if bars or S.get("bars") else None; g = P + "/logo.png"; S["logo"] = "data:image/png;base64," + base64.b64encode(open(g, "rb").read()).decode() if os.path.exists(g) else None; S["look"] = look or S.get("look"); S["format"] = "tall" if tall else "wide"; return S


def tags(S): return dict(title=f"{S['title']} - {S['subtitle']}", artist=S["brand"], comment="Made with MASH Tube Video Skill")


def do_render(P, name, fps, look, bars=False):
    import render, check
    S = ready(P, look, bars=bars); bad = check.plan(S); say("plan:\n" + check.report(bad))
    if any(b["level"] == "fix" for b in bad): raise SystemExit("Fix the FIX lines in storyboard.json first.")
    say("filming", round(S["duration"] * fps), "frames"); render.film(S, P + "/film.mp4", fps)
    for a, t in (("karaoke", "Karaoke"), ("singalong", "Sing-along")): o = f"{P}/{name} - {t}.mp4"; render.mux(P + "/film.mp4", f"{P}/{a}.wav", o, P + "/karaoke.srt", tags=tags(S)); i, bad = check.film(o); say("done:", o, i, "\n" + check.report(bad))


def do_shorts(P, name, fps, look, part, length, bars=False):
    import render, check, sound
    S = ready(P, look, True, "singalong", bars); S["clip"] = [float(x) for x in part.split(",")] if part else list(sound.best_part(S["lines"], P + "/singalong.wav", length, S["beat"])); say(f"best part: {S['clip'][0]} to {S['clip'][1]} s"); render.film(S, P + "/short.mp4", fps)
    o = f"{P}/{name} - Short.mp4"; render.mux(P + "/short.mp4", P + "/singalong.wav", o, tags=tags(S), clip=S["clip"]); i, bad = check.film(o); say("done:", o, i, "\n" + check.report(bad))


def do_bangla(f, P=None, repair=False, quiet=False):
    """Spelling and typing check of Bangla lyrics: FIX lines are always wrong, CHECK lines need a look."""
    import bangla_check as B
    found, eng = B.check_file(f, quiet=quiet); rep = B.report(found, eng, f)
    if P: open(P + "/bangla_check.txt", "w", encoding="utf8").write(rep + "\n")
    if not quiet: say(rep)
    if repair:
        root, ext = os.path.splitext(f); say("repaired copy (FIX lines only, check it):", B.fix_file(f, root + " (fixed)" + ext))
    return found


def do_check(P, look, tall):
    import render, check
    S = ready(P, look, tall); L = S["lines"]; step = max(1, len(L) // 20); at = [round((l["start"] + l["end"]) / 2, 2) for l in L[::step]]; bad = check.plan(S)
    if os.path.exists(P + "/karaoke.srt"):
        try:
            for b in do_bangla(P + "/karaoke.srt", P, quiet=True):
                if b["level"] in ("FIX", "CHECK", "STYLE"): bad.append(dict(level="fix" if b["level"] == "FIX" else "look", what=f"Bangla {b['level'].lower()}: {b['word']} (line {b['line']} of karaoke.srt)", fix=(b["fix"] + ": " if b["fix"] else "") + b["why"]))
        except Exception as e: say("Bangla check skipped:", e)
    for t, r in zip(at, render.stills(S, at, P, ask="contrast")):
        if min(r["white"], r["gold"]) < 3: bad.append(dict(level="fix", what=f"lyrics hard to read at {t} s (contrast {min(r.values())})", fix="use a calmer picture there, or a darker mood"))
    for f in sorted(os.listdir(P)):
        if f.endswith((" - Karaoke.mp4", " - Sing-along.mp4", " - Short.mp4")): i, b = check.film(P + "/" + f); say(i); bad += b; check.sheet(P + "/" + f, P + "/check - " + f[:-4] + ".jpg")
    save(bad, P + "/check.json"); say(check.report(bad)); return bad


def do_pack(P, name, thumb_at):
    """Everything the upload page asks for, in one folder."""
    import render
    S = ready(P); U = P + "/upload"; os.makedirs(U, exist_ok=True); m = load(P + "/match.json"); pic = S.get("pictures") or {}
    def face(s): f = pic.get(s.get("picture"), {}).get("faces", []); return (("line" in s) + min(2, len(f)) + 3 * max([q["r"] for q in f], default=0) + (s["scene"] in ("sit", "smile", "swing", "dance", "ribbon"))) if f and s["scene"] not in ("lonely", "maan", "moon") else 0
    hero = max(S["shots"], key=face)          # a cover needs a happy face
    f = render.stills(S, [thumb_at or (hero["start"] + hero["end"]) / 2 + .3], U, fn="thumb", name="thumbnail.jpg")[0]; ch = [(0, "শুরু")]; L = S["lines"]
    for i, l in enumerate(L):
        g = l["start"] - (L[i - 1]["end"] if i else 0)
        if g > 9:
            if i and L[i - 1]["end"] - ch[-1][0] >= 10: ch.append((L[i - 1]["end"], S["interlude"].strip("♪ ")))
            if l["start"] - 1 - ch[-1][0] >= 10: ch.append((l["start"] - 1, l["text"]))
    c = "\n".join(f"{int(t // 60)}:{int(t % 60):02d} {n}" for t, n in ch) if len(ch) > 2 else ""; k = m["key"]
    open(U + "/youtube.txt", "w", encoding="utf8").write(f"TITLE\n{S['title']} | {S['subtitle']} | Karaoke with Bangla Lyrics\n\nDESCRIPTION\n{S['title']} - {S['subtitle']}\n{S['facts']}\nScale: {k['tonic']} {k['mode']}   Tempo: {round(m['bpm'])} BPM   Taal: {m['taal'].title()}\n\nSinger:\nLyrics:\nMusic:\n\n{c}\n\n{S['brand']}\n\nTAGS\n{S['title']}, {name} karaoke, bangla karaoke, বাংলা কারাওকে, karaoke with lyrics, {k['tonic']} {k['mode']} karaoke, {m['taal']} taal\n\nBEFORE YOU PRESS PUBLISH\n1. Fill in singer, lyrics and music. You need the right to use the song.\n2. Upload the .srt file as Bangla subtitles.\n3. If the voice or the pictures were made with AI and look real, turn on 'Altered or synthetic content'.\n")
    shutil.copy(P + "/karaoke.srt", U + "/subtitles.srt"); say("ready:", U, os.listdir(U))


def main():
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")          # Bangla on a Windows console
    if len(sys.argv) > 1 and sys.argv[1] in ("shot", "film", "join", "movie"): import importlib; return importlib.import_module({"shot": "shots"}.get(sys.argv[1], sys.argv[1])).main(sys.argv[2:])
    p = argparse.ArgumentParser(formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); p.add_argument("cmd", choices="doctor setup ref srt parts match tune story pictures prompt stills check render shorts pack make lyrics bangla".split()); p.add_argument("src", nargs="?")
    p.add_argument("-p", "--project", default="mashtube_project"); p.add_argument("--lyrics"); p.add_argument("--ref"); p.add_argument("--lang"); p.add_argument("--title", default="কারাওকে"); p.add_argument("--artist", default="")
    p.add_argument("--subtitle", default="কারাওকে"); p.add_argument("--credit", default="", help="who wrote words and tune, on the opening"); p.add_argument("--brand", default="MASHWOOD CREATIONS"); p.add_argument("--thanks", default="ধন্যবাদ"); p.add_argument("--images"); p.add_argument("--at", default="5"); p.add_argument("--fps", type=int, default=30); p.add_argument("--choice", help="choice.json saved from the tuner"); p.add_argument("--parts", action="store_true", help="with setup: also the models that split a song into six parts"); p.add_argument("--serve", action="store_true", help="open the tuner here and save straight into the project"); p.add_argument("--keep-taal", action="store_true", help="change scale and loy only")
    p.add_argument("--style-image"); p.add_argument("--theme", default=""); p.add_argument("--facts", help="JSON with corrections for the music prompt: instruments, genre, mood, singer, era, production"); p.add_argument("--no-check", action="store_true", help="keep the lyrics file order even where the singer differs")
    p.add_argument("--look", choices="none warm cool rose film".split()); p.add_argument("--tall", action="store_true", help="stills and check in the phone shape"); p.add_argument("--part", help="shorts: from,to in seconds"); p.add_argument("--length", type=float, default=58, help="shorts: longest length in seconds")
    p.add_argument("--repair", action="store_true", help="bangla: also write a copy with the FIX lines repaired"); p.add_argument("--logo", help="the user's own channel logo; its background is taken away and it stays in the project"); p.add_argument("--bars", action="store_true", help="sound bars that move with the music (off by default)")
    a = p.parse_args(); P = a.project; os.makedirs(P, exist_ok=True); name = "".join(ch if ch.isalnum() or ch in " ._-" or 0x0980 <= ord(ch) <= 0x09FF else " " for ch in a.title).strip() or "karaoke"
    if a.logo: import logo; say("logo ready:", logo.clean(a.logo, P + "/logo.png"))
    if a.cmd == "doctor": sys.exit(0 if doctor() else 1)
    if a.cmd == "setup": return setup(a.parts)
    if a.cmd in ("ref", "srt", "parts", "match", "make", "prompt", "bangla") and not a.src: p.error("give a file or link")
    if a.cmd == "bangla": sys.exit(1 if any(b["level"] == "FIX" for b in do_bangla(a.src, P, a.repair)) else 0)
    if a.cmd in ("ref", "make") or (a.cmd == "match" and a.ref and not a.ref.endswith(".json")):
        import reference
        r = a.src if a.cmd == "ref" else a.ref
        if r and not r.endswith(".json"): x = reference.study(r, P + "/reference", a.lang or "bn"); say(f"reference: {x['bpm']} BPM, {x['taal']}, {x['key']['tonic']} {x['key']['mode']}"); a.ref = P + "/reference/ref.json"
    if a.cmd == "prompt": return do_prompt(a.src, P, a.lang, a.theme, a.lyrics, a.facts)
    if a.cmd == "tune":
        import tune; f = tune.build(P, a.ref if a.ref and a.ref.endswith(".json") else None, a.title); say("tuner ready:", f); return tune.serve(P, f, say) if a.serve else None
    if a.cmd == "pictures": return do_pictures(P, a.style_image)
    if a.cmd == "lyrics":
        import reference
        r = reference.find_lyrics(a.artist, a.title); 
        if not r: sys.exit("No free lyrics found. Give a lyrics file, or run srt without one.")
        f = P + ("/found.lrc" if r[1] else "/found.txt"); open(f, "w", encoding="utf8").write(r[0]); return say("saved", f, "- lyrics belong to their writers, check you may use them")
    if a.cmd == "parts": return do_parts(a.src, P)
    if a.cmd in ("srt", "make"): do_srt(a.src, a.lyrics, P, a.lang, not a.no_check)
    if a.cmd in ("match", "make"): do_match(a.src, a.ref, P, a.keep_taal, a.choice)
    if a.cmd in ("story", "make"): do_story(P, a.title, a.subtitle, a.brand, a.thanks, a.images, a.credit)
    if a.cmd == "stills":
        import render
        for f in render.stills(ready(P, a.look, a.tall), [float(x) for x in a.at.split(",")], P, name="still_tall_{:07.2f}.jpg" if a.tall else "still_{:07.2f}.jpg"): say(f)
    if a.cmd == "check": sys.exit(1 if any(b["level"] == "fix" for b in do_check(P, a.look, a.tall)) else 0)
    if a.cmd == "shorts": return do_shorts(P, name, a.fps, a.look, a.part, a.length, a.bars)
    if a.cmd == "pack": return do_pack(P, name, float(a.at) if a.at != "5" else None)
    if a.cmd in ("render", "make"): do_render(P, name, a.fps, a.look, a.bars)


if __name__ == "__main__": main()
