"""AI movie maker: lyrics or an idea in, a finished film out. The agent understands and writes the story, this file plans, checks, writes every job for a free local picture and video model, and cuts the film. MASHWOOD CREATIONS

  python mashtube.py movie new  -p P --lyrics song.srt [--song song.mp3] [--style MY.jpg | --look drama] [--people "Bangladeshi"] [--tall]
  python mashtube.py movie new  -p P --idea "a boatman finds a letter" --length 60 [--style MY.jpg] [--people "Bangladeshi"]
  python mashtube.py movie check -p P             is every line understood, is the story whole, do the shots vary
  python mashtube.py movie jobs  -p P [--fast]    one job for each picture and clip, and two files to double-click
  python mashtube.py movie sheet -p P             all pictures on one page, to look at before the long part
  python mashtube.py movie cut   -p P [--sound voice.wav] [--draft]     the finished film, on the exact times of the song

Free and private: FLUX.2 klein 4B for pictures and Wan 2.2 5B for movement, both Apache 2.0, on the user's own ComfyUI.
No graphics card? P/movie/to_make.md has the same prompts for any website; save the results under the names shown.
"""
import argparse, difflib, glob, json, math, os, re, shutil, subprocess, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__)); KIT = os.path.join(HERE, "..", "movie")
MELT, FPS, CLIP = .6, 24, 121 / 24            # dissolve, frames a second, longest clip of the video model
LONG = CLIP * 1.25 - MELT                    # longest shot: a clip slowed by a quarter still moves naturally
HOUSE = json.load(open(os.path.join(KIT, "house.json"), encoding="utf8"))      # skin, faces, light and colour that every film gets
NEVER = "plain bare hair parting showing only natural hair and skin"
AVOID = HOUSE["avoid"] + ", sindoor, vermilion, red hair parting, jewellery in the hair parting, maang tikka, text, letters, subtitles, logo, watermark, extra fingers, deformed hands, two heads, blurry, low quality, shaking camera, fast zoom, flashing light"
# cinema grade, worked in 10 bit: film curve, warm lights, light teal shadows, fuller colour; middle tones (skin) stay bright. Fine grain hides colour steps
GRADE = "format=gbrp10le,curves=all='0/0.008 0.12/0.092 0.28/0.29 0.45/0.5 0.65/0.72 0.86/0.92 1/0.99',colorbalance=rs=-0.02:bs=0.025:rh=0.012:bh=-0.01,vibrance=intensity=0.1,noise=alls=2:allf=t,"
SIZES = {"far": "Extreme wide shot, the place fills the picture, people are small", "wide": "Wide shot, whole bodies and the place", "medium": "Medium shot from the waist up", "close": "Close-up of the face, eyes in the upper third", "detail": "Extreme close detail of hands or an object", "over": "Over-the-shoulder shot, one person soft in front, the other in focus"}
MOVES = {"still": "The camera stands still", "in": "The camera moves in very slowly", "side": "The camera glides very slowly sideways", "up": "The camera rises very slowly", "follow": "The camera follows at an even, slow pace"}
WILD = r"\b(shak(e|es|y|ing)|whip|strobe|flash(es|ing)?|crash zoom|fast zoom|glitch|neon|spin(s|ning)?)\b"
DARK = r"\b(brown|dark|dusky|tan(ned)?|deep|black|olive|wheatish)[ -](skin|skinned|complexion)|\b(skin|complexion) (is |tone )?(brown|dark|dusky|tanned)"
PERSON = r"\b(man|men|woman|women|girl|girls|boy|boys|lady|soldier|person|people|face|faces|hair|beard|chinese|bangladeshi|indian|dress|saree|armou?r)\b"


def say(*a): print(*a, flush=True)
def load(p): return json.load(open(p, encoding="utf8"))
def save(x, p): json.dump(x, open(p, "w", encoding="utf8"), ensure_ascii=False, indent=1)
def norm(s): return re.sub(r"[^\w\u0900-\u0dff]+", " ", unicodedata.normalize("NFC", s).lower()).strip()


# ------------------------------------------------------------------ reading the song
def read_lyrics(path):
    """[(start, end, text)] from .srt, .vtt, .lrc or the lines.json of this skill."""
    if path.endswith(".json"): return [(l["start"], l["end"], l["text"]) for l in load(path)]
    t = open(path, encoding="utf-8-sig").read().replace("\r", ""); sec = lambda s: sum(float(x) * 60 ** i for i, x in enumerate(reversed(s.replace(",", ".").split(":")))); out = []
    if "-->" in t:
        for b in re.split(r"\n\s*\n", t):
            m = re.search(r"([\d:.,]+)\s*-->\s*([\d:.,]+)[^\n]*\n(.+)", b, re.S)
            if m and (x := re.sub(r"<[^>]+>", "", " ".join(m[3].split()))): out.append((sec(m[1]), sec(m[2]), x))
    else:
        for l in t.split("\n"):
            s = re.findall(r"\[(\d+:\d+(?:[.:]\d+)?)\]", l); x = " ".join(re.sub(r"[\[<][\d:.]+[\]>]", "", l).split())
            if x: out += [(sec(a), None, x) for a in s]
        out.sort(); out = [(a, b or min(a + 6, out[i + 1][0] if i + 1 < len(out) else a + 5), x) for i, (a, b, x) in enumerate(out)]
    if not out: raise SystemExit("These lyrics have no times. First make them: mashtube.py srt SONG --lyrics L.txt -p P")
    return sorted(out)


def length_of(f): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True, check=True).stdout)


def loudness(song, spans):
    """0 to 1 for each span: how strong the music is there."""
    import numpy as np
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", song, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True, check=True).stdout, "<i2").astype("f4")
    r = [float(np.sqrt((x[int(a * 8000):max(int(a * 8000) + 1, int(b * 8000))] ** 2).mean() + 1)) if int(a * 8000) < len(x) else 1. for a, b in spans]; lo, hi = min(r), max(r); return [round((v - lo) / max(1e-6, hi - lo), 2) for v in r]


def refrains(texts):
    """The same number for lines that come back."""
    ids, seen = [], []
    for t in map(norm, texts):
        k = next((i for i, s in enumerate(seen) if difflib.SequenceMatcher(None, s, t).ratio() > .84), None)
        if k is None: seen.append(t); k = len(seen) - 1
        ids.append(k)
    return [k if ids.count(k) > 1 else None for k in ids]


def slots(lines, duration):
    """Shots without a hole from first to last second. A cut comes just before a line starts, no shot is longer than the video model can make."""
    longest = LONG; cuts = [0.0]; t = 0.0
    for a, b, _ in lines:
        a = max(0, a - .12)
        if a - t >= 2.2: cuts.append(a); t = a
    cuts.append(duration); out = []
    if len(cuts) > 2 and cuts[-1] - cuts[-2] < 1.8: cuts.pop(-2)
    for a, b in zip(cuts, cuts[1:]):
        n = max(1, math.ceil((b - a) / longest - 1e-6)); out += [(a + (b - a) * i / n, a + (b - a) * (i + 1) / n) for i in range(n)]
    return [(round(a, 3), round(b, 3)) for a, b in out]


# ------------------------------------------------------------------ the sample picture
def read_style(photo, out):
    """Facts about light and colour. The people in it are never described and never reach the pictures of the film."""
    import cv2, numpy as np
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(photo)).convert("RGB"); im.thumbnail((1280, 1280)); im.save(out, quality=93); a = np.asarray(im); lab = cv2.cvtColor(a, cv2.COLOR_RGB2LAB).astype("f4"); s = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)[..., 1].mean() / 255; L = lab[..., 0] / 255
    px = cv2.resize(a, (96, 96), interpolation=cv2.INTER_AREA).reshape(-1, 3).astype("f4"); cv2.setRNGSeed(1); _, lb, c = cv2.kmeans(px, 5, None, (3, 30, .5), 3, cv2.KMEANS_PP_CENTERS); order = np.argsort(-np.bincount(lb.ravel(), minlength=5))
    words = ["low-key, dark" if L.mean() < .33 else "bright, airy" if L.mean() > .62 else "balanced exposure", "strong contrast" if L.std() > .26 else "soft contrast" if L.std() < .15 else "medium contrast", "warm" if lab[..., 2].mean() > 134 else "cool" if lab[..., 2].mean() < 125 else "neutral colour", "rich saturated colour" if s > .48 else "muted colour" if s < .25 else "natural colour"]
    return dict(measured=", ".join(words), palette=["#%02x%02x%02x" % tuple(int(v) for v in c[i]) for i in order])


# ------------------------------------------------------------------ the plan
def new(a, P, M):
    if os.path.exists(M + "/movie.json") and not a.again: raise SystemExit(f"{M}/movie.json is already there. Add --again to start over (the old one is kept as movie-old.json).")
    if os.path.exists(M + "/movie.json"): os.replace(M + "/movie.json", M + "/movie-old.json")
    ly = a.lyrics or (P + "/lines_new.json" if os.path.exists(P + "/lines_new.json") and not a.idea else None); song = a.song or (P + "/singalong.wav" if ly and os.path.exists(P + "/singalong.wav") else None)
    if not ly and not a.idea: raise SystemExit("Give --lyrics song.srt or --idea \"what the film is about\"")
    lines = read_lyrics(ly) if ly else []; dur = length_of(song) if song else (lines[-1][1] + 4 if lines else a.length)
    if lines and lines[-1][1] > dur + .5: raise SystemExit(f"The lyrics end at {lines[-1][1]:.1f} s but the song is {dur:.1f} s long. They do not belong together.")
    sl = slots(lines, dur); e = loudness(song, sl) if song else [None] * len(sl); rf = refrains([l[2] for l in lines]); looks = load(KIT + "/looks.json")
    st = dict(words=looks[a.look] if a.look else ("" if a.style else looks["drama"]), photo=None)
    if a.style: st.update(photo="movie/style.jpg", **read_style(a.style, M + "/style.jpg"))
    L = [dict(n=i + 1, start=round(x, 3), end=round(y, 3), text=t, refrain=rf[i], means="", feels="") for i, (x, y, t) in enumerate(lines)]
    S = [dict(n=i + 1, start=x, end=y, lines=[l["n"] for l in L if min(y, l["end"]) - max(x, l["start"]) > .35 or x - .2 <= l["start"] < y - .2], energy=e[i], size="", move="", place="", time="", cast=[], action="", motion="", why="") for i, (x, y) in enumerate(sl)]
    J = dict(title=a.title or "", kind="song" if lines else "idea", idea=a.idea or "", song=os.path.abspath(song) if song else None, duration=round(dur, 3), tall=a.tall, people=a.people or "", people_look=HOUSE["people"], style=st, story=dict(theme="", logline="", want="", obstacle="", turn="", ending="", thread=""), cast=[], places=[], lines=L, shots=S)
    save(J, M + "/movie.json"); say(f"{len(L)} lines, {sum(l['refrain'] is not None for l in L)} of them come back, {len(S)} shots over {dur:.1f} s -> {M}/movie.json")
    if a.style: say("sample picture measured:", st["measured"], st["palette"], "\nNow LOOK at movie/style.jpg and write style.words: light, material, lens, line, colour. No people, clothes or places from it.")
    say("Next: read movie/guide.md of the skill, fill movie.json, then: movie check")


def check(J):
    out = []; fix = lambda w, h: out.append(("FIX ", w, h)); look = lambda w, h: out.append(("LOOK", w, h)); S, C, Q = J["shots"], {c["id"]: c for c in J["cast"]}, {p["id"]: p for p in J["places"]}
    for k in ("theme", "logline", "want", "obstacle", "turn", "ending", "thread"):
        if not J["story"].get(k, "").strip(): fix(f"story.{k} is empty", "understand the whole text first, then write it")
    w = J["style"]["words"]
    if len(w.split()) < 12: fix("style.words is too short", "light, material, lens, line and colour in one sentence")
    if J["style"].get("photo") and (m := re.findall(PERSON, w, re.I)): fix(f"style.words talks about people or clothes: {', '.join(sorted({x.lower() if isinstance(x, str) else x[0] for x in m}))}", "the sample gives only the look, the people of this film are new")
    if not C: fix("no cast", "at least one person with id, name, look, clothes")
    for c in C.values():
        if len((c.get("look", "") + c.get("clothes", "")).split()) < 14: fix(f"cast {c['id']} is thin", "age, skin, face, hair, build; clothes with colour and cloth. The same words go into every picture")
        if J["people"] and not any(x in c.get("look", "").lower() for x in J["people"].lower().split()): fix(f"cast {c['id']} does not say {J['people']}", "write it in look, the user asked for it")
        if J.get("people_look", HOUSE["people"]) == HOUSE["people"] and (m := re.search(DARK, c.get("look", ""), re.I)): fix(f"cast {c['id']} says '{m[0]}'", "house look: fair bright skin for everybody. Leave skin out of look, it is added by itself. Another skin tone only when the user asks: change people_look")
        if not c.get("sex"): fix(f"cast {c['id']} has no sex", "woman or man, for the hair rule")
        if not str(c.get("age", "")).isdigit(): fix(f"cast {c['id']} has no age", "a number")
    for p in Q.values():
        if len(p.get("look", "").split()) < 8: fix(f"place {p['id']} is thin", "what stands where, light source, season")
    for l in J["lines"]:
        if len(l["means"].split()) < 3: fix(f"line {l['n']} is not understood yet: {l['text']}", "means: what the singer really says here, idioms explained")
        if not l["feels"]: fix(f"line {l['n']} has no feeling", "one or two words")
        if not any(l["n"] in s["lines"] for s in S): fix(f"line {l['n']} has no shot", "add its number to the shot that plays there")
    if S and (abs(S[0]["start"]) > .01 or abs(S[-1]["end"] - J["duration"]) > .05): fix("the shots do not cover the whole film", "first start 0, last end = duration")
    prev = None; seen = []; run = 1
    for s in S:
        n = f"shot {s['n']} ({s['start']:.1f} s)"; d = s["end"] - s["start"]
        if prev and abs(prev["end"] - s["start"]) > .02: fix(f"hole or overlap before {n}", "start = end of the shot before")
        if d > LONG + .05: fix(f"{n} is {d:.1f} s", f"split it, {LONG:.1f} s is the most")
        if d < 1.2: look(f"{n} is only {d:.1f} s", "join it with a neighbour")
        if s["size"] not in SIZES: fix(f"{n} size '{s['size']}'", " ".join(SIZES))
        if s["move"] not in MOVES: fix(f"{n} move '{s['move']}'", " ".join(MOVES))
        if s["place"] not in Q: fix(f"{n} place '{s['place']}'", "use an id from places")
        for c in s["cast"]:
            if c not in C: fix(f"{n} cast '{c}'", "use ids from cast")
        if len(s["cast"]) > 2: fix(f"{n} has {len(s['cast'])} named people", "two at most, faces mix up above that. Others: 'people far behind, soft'")
        if len(s["action"].split()) < 8: fix(f"{n} action is empty or thin", "one visible thing that happens, with face and hands")
        if len(s["motion"].split()) < 4: fix(f"{n} motion is empty or thin", "what moves in these seconds: one small act, plus wind, water or cloth")
        if not s["why"].strip(): fix(f"{n} has no why", "how it shows the line, or moves the story")
        if m := re.search(WILD, s["action"] + " " + s["motion"], re.I): fix(f"{n}: '{m[0]}'", "house style is calm: no shake, whip, flash or neon")
        if re.search(r"sindoor|vermil+ion|সিঁদুর", json.dumps(s, ensure_ascii=False), re.I): fix(f"{n} has sindoor", "never in this house, take it out")
        if re.search(r"\b(sign|letter|text|words?|book page) (that )?(says|reads|written)", s["action"], re.I): look(f"{n} wants readable text", "video models cannot write. Show the paper from far or from behind")
        k = norm(s["action"]); near = next((x for x in seen if difflib.SequenceMatcher(None, x[1], k).ratio() > .82), None)
        if k and near: look(f"{n} nearly repeats shot {near[0]}", "a refrain comes back to the same place, but something has changed")
        seen.append((s["n"], k)); run = run + 1 if prev and prev["size"] == s["size"] else 1
        if run == 3 and s["size"]: look(f"three '{s['size']}' shots in a row at {n}", "change one")
        prev = s
    f = [s for s in S if s["cast"]]
    if S and f and not any(s["size"] == "close" for s in S): look("no close-up in the whole film", "feeling lives in faces")
    if S and not any(s["size"] in ("far", "wide") for s in S[:3]): look("the first shots never show where we are", "one wide shot early")
    for c in C:
        if not any(c in s["cast"] for s in S): look(f"cast {c} is never seen", "take it out or use it")
    return out


# ------------------------------------------------------------------ prompts
def _person(c, J):
    man = not c["sex"].lower().startswith(("w", "f", "g")); skin = J.get("people_look", HOUSE["people"]); skin = skin.replace("beautiful", "handsome") if man else skin
    return f"{c['name']}: {c['age']}-year-old {c['sex']} with {skin}, {c['look']}, wearing {c['clothes']}" + (f", {NEVER}" if c["sex"].lower().startswith(("w", "f", "g")) else "")
def _film(J): return f"{J['style']['words']}, {HOUSE['grade']}"
def _shape(J): return "Tall 9:16 picture" if J["tall"] else "Wide 16:9 picture"


def prompt(J, kind, x):
    """Words for a picture. Reference pictures are image 1, image 2 ... in the order of refs()."""
    st = _film(J); copy = "Take only light, colour, material and rendering from image 1. Invent a completely different person and place, copy no face, clothes, object or text from it. " if J["style"].get("photo") else ""
    if kind == "cast": return f"{copy}{st}. Portrait of one person, front view from the waist up, calm natural face, both eyes visible, empty hands, plain dark backdrop, {HOUSE['light']}. {_person(x, J)}. No text."
    if kind == "place": return f"{copy}{st}. {_shape(J)} of an empty place without people: {x['look']}. No text."
    C = {c["id"]: c for c in J["cast"]}; p = next(q for q in J["places"] if q["id"] == x["place"]); who = [C[i] for i in x["cast"]]
    r = " ".join(f"Image {i + 1} is {c['name']}, keep exactly this face, hair and clothes." for i, c in enumerate(who)) + f" Image {len(who) + 1} is the place, keep its look."
    room = " Faces and hands in the upper half, the lower third calm and darker, the lyrics stand there." if J["kind"] == "song" else ""
    return f"{r} New picture, one single film frame. {_shape(J)}. {SIZES[x['size']]}. {x['action']}. Place: {p['look']}, {x['time'] or 'same light'}. {' '.join(_person(c, J) + '.' for c in who) + ' ' + HOUSE['light'] + '.' if who else 'No people.'} {st}.{room} No text, no split screen."


def short_prompt(J, kind, x):
    """SDXL reads the first words best and takes no reference pictures: subject first, style last."""
    st = _film(J)
    if kind == "cast": return f"portrait from the waist up, {_person(x, J)}, plain dark backdrop, {HOUSE['light']}, {st}"
    if kind == "place": return f"{x['look']}, no people, {st}"
    p = next(q for q in J["places"] if q["id"] == x["place"]); who = [_person(c, J) for c in J["cast"] if c["id"] in x["cast"]]; return f"{SIZES[x['size']]}, " + (", ".join(who) + f", {HOUSE['light']}, " if who else "") + x["action"] + "," + f" {p['look']}, {st}"


def motion(J, s): return f"{s['motion']}. {MOVES[s['move']]}. Natural slow movement, steady picture, faces stay the same, light and skin tone stay the same. {_film(J)}"


def files(J):
    """Everything the film needs, in the order it must be made: (kind, name, thing, file)."""
    return [("cast", c["id"], c, f"cast/{c['id']}.png") for c in J["cast"]] + [("place", p["id"], p, f"places/{p['id']}.png") for p in J["places"]] + [("frame", f"{s['n']:03d}", s, f"frames/{s['n']:03d}.png") for s in J["shots"]] + [("clip", f"{s['n']:03d}", s, f"clips/{s['n']:03d}.mp4") for s in J["shots"]]


def refs(J, kind, x):
    if kind in ("cast", "place"): return ["style.jpg"] if J["style"].get("photo") else []
    if kind == "frame": return [f"cast/{i}.png" for i in x["cast"]] + [f"places/{x['place']}.png"]
    return [f"frames/{x['n']:03d}.png"]


# ------------------------------------------------------------------ ComfyUI graphs (wiring as in the official templates)
def node(k, **i): return dict(class_type=k, inputs=i)


def picture_graph(text, w, h, seed, n, model):
    if model == "sdxl":
        return {"4": node("CheckpointLoaderSimple", ckpt_name="sd_xl_base_1.0.safetensors"), "6": node("CLIPTextEncode", text=text, clip=["4", 1]), "7": node("CLIPTextEncode", text=AVOID.replace("dark face, tanned skin", "(dark face, tanned skin:1.3)"), clip=["4", 1]), "5": node("EmptyLatentImage", width=w, height=h, batch_size=1),
                "3": node("KSampler", seed=seed, steps=28, cfg=6.0, sampler_name="dpmpp_2m", scheduler="karras", denoise=1.0, model=["4", 0], positive=["6", 0], negative=["7", 0], latent_image=["5", 0]), "8": node("VAEDecode", samples=["3", 0], vae=["4", 2]), "9": node("SaveImage", filename_prefix="mash_movie", images=["8", 0])}
    g = {"1": node("UNETLoader", unet_name="flux-2-klein-4b-fp8.safetensors", weight_dtype="default"), "2": node("CLIPLoader", clip_name="qwen_3_4b_fp4_flux2.safetensors", type="flux2", device="default"), "3": node("VAELoader", vae_name="flux2-vae.safetensors"), "4": node("CLIPTextEncode", text=text, clip=["2", 0]), "5": node("ConditioningZeroOut", conditioning=["4", 0]),
         "6": node("EmptyFlux2LatentImage", width=w, height=h, batch_size=1), "7": node("RandomNoise", noise_seed=seed), "8": node("KSamplerSelect", sampler_name="euler"), "9": node("Flux2Scheduler", steps=4, width=w, height=h)}; pos, neg = ["4", 0], ["5", 0]
    for i in range(n):
        a = 20 + i * 5; g[str(a)] = node("LoadImage", image=""); g[str(a + 1)] = node("ImageScaleToTotalPixels", image=[str(a), 0], upscale_method="lanczos", megapixels=.6 if n > 1 else 1.0, resolution_steps=16); g[str(a + 2)] = node("VAEEncode", pixels=[str(a + 1), 0], vae=["3", 0])
        g[str(a + 3)] = node("ReferenceLatent", conditioning=pos, latent=[str(a + 2), 0]); g[str(a + 4)] = node("ReferenceLatent", conditioning=neg, latent=[str(a + 2), 0]); pos, neg = [str(a + 3), 0], [str(a + 4), 0]
    g.update({"10": node("CFGGuider", model=["1", 0], positive=pos, negative=neg, cfg=1.0), "11": node("SamplerCustomAdvanced", noise=["7", 0], guider=["10", 0], sampler=["8", 0], sigmas=["9", 0], latent_image=["6", 0]), "12": node("VAEDecode", samples=["11", 0], vae=["3", 0]), "13": node("SaveImage", filename_prefix="mash_movie", images=["12", 0])}); return g


def clip_graph(text, w, h, seed, frames, fast):
    g = {"37": node("UNETLoader", unet_name="wan2.2_ti2v_5B_fp16.safetensors", weight_dtype="fp8_e4m3fn"), "38": node("CLIPLoader", clip_name="umt5_xxl_fp8_e4m3fn_scaled.safetensors", type="wan", device="default"), "39": node("VAELoader", vae_name="wan2.2_vae.safetensors"), "20": node("LoadImage", image=""),
         "55": node("Wan22ImageToVideoLatent", vae=["39", 0], width=w, height=h, length=frames, batch_size=1, start_image=["20", 0]), "6": node("CLIPTextEncode", text=text, clip=["38", 0]), "7": node("CLIPTextEncode", text=AVOID + ", still picture, morphing face, distorted body", clip=["38", 0]), "48": node("ModelSamplingSD3", model=["37", 0], shift=5.0 if fast else 8.0),
         "3": node("KSampler", seed=seed, steps=4 if fast else 20, cfg=1.0 if fast else 5.0, sampler_name="uni_pc", scheduler="simple", denoise=1.0, model=["48", 0], positive=["6", 0], negative=["7", 0], latent_image=["55", 0]), "8": node("VAEDecodeTiled", samples=["3", 0], vae=["39", 0], tile_size=256, overlap=64, temporal_size=64, temporal_overlap=8),
         "57": node("CreateVideo", images=["8", 0], fps=float(FPS)), "58": node("SaveVideo", video=["57", 0], filename_prefix="mash_movie", format="auto", codec="h264", **{"format.codec": "h264"})}
    if fast: g["40"] = node("LoraLoaderModelOnly", model=["37", 0], lora_name="Wan22_TI2V_5B_Turbo_lora_rank_64_fp16.safetensors", strength_model=1.0); g["48"]["inputs"]["model"] = ["40", 0]
    return g


def jobs(a, J, M):
    bad = [x for x in check(J) if x[0] == "FIX "]
    if bad: report(check(J)); raise SystemExit("Fix the FIX lines first.")
    D = M + "/jobs"; shutil.rmtree(D, ignore_errors=True); os.makedirs(D); w, h = (704, 1280) if J["tall"] else (1280, 704); T = ["# Pictures and clips to make by hand", "", "Only needed without the double-click files. Any free website or app is fine. Attach the pictures named under *attach*, in that order. Save the result under the file name in this folder. No graphics card and no clips: make only the pictures, `movie cut` gives them a slow camera.", ""]
    for i, (kind, name, x, out) in enumerate(files(J)):
        seed = int(x.get("seed") or 1000 + i * 17); r = refs(J, kind, x)
        if kind == "clip": n = min(121, 4 * math.ceil((x["end"] - x["start"] + MELT + .05) * FPS / 4) + 1); text = motion(J, x); g = clip_graph(text, w, h, seed, n, a.fast); need = [["20", r[0]]]
        else: ww, hh = (832, 1216) if kind == "cast" else (w, h); text = prompt(J, kind, x); m = a.pictures; g = picture_graph(short_prompt(J, kind, x).replace("very fair light skin", "(very fair light skin:1.35)") if m == "sdxl" else text, ww, hh, seed, 0 if m == "sdxl" else len(r), m); need = [] if m == "sdxl" else [[str(20 + k * 5), f] for k, f in enumerate(r)]
        save(dict(kind=kind, out=out, needs=need, graph=g), f"{D}/{i + 1:04d}-{kind}-{name}.json"); T += [f"## {out}", *([f"attach: {', '.join(r)}", ""] if r else []), "```", text, "```", ""]
        if kind == "clip": T += [f"length: {min(5, x['end'] - x['start'] + MELT):.1f} seconds or more, no sound", ""]
    open(M + "/to_make.md", "w", encoding="utf8").write("\n".join(T)); shutil.copy(KIT + "/maker.py", M + "/maker.py")
    for n, arg in (("1 MAKE PICTURES", "pictures"), ("2 MAKE CLIPS", "clips")): open(f"{M}/{n}.bat", "w", newline="\r\n").write(f'@echo off\r\ncd /d "%~dp0"\r\nwhere py >nul 2>nul && (py -3 maker.py {arg}) || (python maker.py {arg})\r\npause\r\n'.replace("\r\n", "\n"))
    c = {k: sum(f[0] == k for f in files(J)) for k in ("cast", "place", "frame", "clip")}; say(f"jobs ready: {c['cast']} people, {c['place']} places, {c['frame']} frames, {c['clip']} clips -> {D}\nOn the computer with ComfyUI: double-click '1 MAKE PICTURES.bat', look at them, then '2 MAKE CLIPS.bat'.\nBy hand: {M}/to_make.md")


def report(r):
    for lvl, w, h in r: say(f"{lvl} {w}  ->  {h}")
    say("nothing to fix" if not r else f"{sum(x[0] == 'FIX ' for x in r)} to fix, {sum(x[0] == 'LOOK' for x in r)} to look at")


def sheet(J, M):
    from PIL import Image, ImageDraw
    F = [(o, n if k != "frame" else f"{n}  " + "/".join(map(str, x["lines"]))) for k, n, x, o in files(J) if k != "clip" and os.path.exists(f"{M}/{o}")]
    if not F: raise SystemExit("No pictures yet.")
    w, h = (220, 392) if J["tall"] else (384, 216); c = 8 if J["tall"] else 5; o = Image.new("RGB", (c * w, math.ceil(len(F) / c) * (h + 18)), (14, 16, 20)); d = ImageDraw.Draw(o)
    for i, (f, n) in enumerate(F): im = Image.open(f"{M}/{f}").convert("RGB"); im.thumbnail((w - 4, h)); x, y = w * (i % c), (h + 18) * (i // c); o.paste(im, (x, y + 18)); d.text((x + 4, y + 3), n, fill="white")
    o.save(M + "/sheet.jpg", quality=90); say("look at:", M + "/sheet.jpg", f"({len(F)} pictures)")
    she = {c["id"] for c in J["cast"] if c["sex"].lower().startswith(("w", "f", "g"))}; H = [o for kind, n, x, o in files(J) if kind in ("cast", "frame") and os.path.exists(f"{M}/{o}") and (x.get("id") in she or she & set(x.get("cast", [])) and x["size"] not in ("far", "detail"))]
    if H:                                                    # the hair of every woman, enlarged: a thin red line is easy to miss on the small page
        o = Image.new("RGB", (3 * 640, math.ceil(len(H) / 3) * 420), (14, 16, 20)); d = ImageDraw.Draw(o)
        for i, f in enumerate(H): im = Image.open(f"{M}/{f}").convert("RGB"); im = im.crop((0, 0, im.width, int(im.height * .5))); im.thumbnail((636, 396)); o.paste(im, (640 * (i % 3), 420 * (i // 3) + 20)); d.text((640 * (i % 3) + 4, 420 * (i // 3) + 4), f, fill="white")
        o.save(M + "/hair.jpg", quality=93); say("look at:", M + "/hair.jpg", "- any red in a parting: zoom in, make that picture again")


# ------------------------------------------------------------------ the cut



def cut(a, J, M):
    """One stream: every shot on its exact time, soft dissolves, colours pulled a little together. Clips that are short are slowed, never looped."""
    import cv2, numpy as np
    W, H = (1080, 1920) if J["tall"] else (1920, 1080); S = J["shots"]; src = []; last = None
    for s in S:
        c, f = f"{M}/clips/{s['n']:03d}.mp4", next((x for e in ("png", "jpg", "jpeg", "webp") if os.path.exists(x := f"{M}/frames/{s['n']:03d}.{e}")), None); k = ("clip", c) if os.path.exists(c) else ("still", f) if f else None
        if not k and not a.draft: raise SystemExit(f"shot {s['n']} has no clip and no frame. Make it, or use --draft to borrow the shot before.")
        k = k or last or next((("still", x) for x in sorted(glob.glob(M + "/frames/*.*"))), None)
        if not k: raise SystemExit("No picture at all yet.")
        src.append(k); last = ("still", f) if f else k
    fit = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}"

    def reader(i):
        s = S[i]; n = round(s["end"] * FPS) - round(s["start"] * FPS) + (tail if i < len(S) - 1 else 0); kind, f = src[i]
        if kind == "still":
            im = cv2.imdecode(np.fromfile(f, np.uint8), cv2.IMREAD_COLOR); h, w = im.shape[:2]; k = max(W / w, H / h) * 1.002; big = im
            for j in range(n):
                z = k * (1 + .05 * (j / max(1, n - 1)) * (n / FPS / 4.5)); yield cv2.warpAffine(big, np.float32([[z, 0, W / 2 - z * w / 2], [0, z, H / 2 - z * h * .48 - H * .02]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
            return
        d = length_of(f); slow = min(1.35, max(1.0, (n / FPS) / d)); p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f, "-an", "-vf", f"setpts={slow:.4f}*PTS" + (f",minterpolate=fps={FPS}:mi_mode=blend" if slow > 1.02 else f",fps={FPS}") + "," + fit, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE); g = None
        for j in range(n):
            b = p.stdout.read(W * H * 3)
            if len(b) == W * H * 3: g = np.frombuffer(b, np.uint8).reshape(H, W, 3)
            if g is None: raise SystemExit("cannot read " + f)
            yield g
        p.stdout.close(); p.wait()

    tail = round(MELT * FPS); stat = []                         # pull every shot a third of the way to the common colour
    for i in range(len(S)):
        k, f = src[i]; g = cv2.imdecode(np.fromfile(f, np.uint8), 1) if k == "still" else cv2.imdecode(np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True).stdout, np.uint8), 1); stat.append(g.reshape(-1, 3).mean(0))
    mid = np.median(np.array(stat), 0); tint = mid / mid.mean(); lut = []
    for m in stat: g = 1 + .33 * (tint / (m / max(1, m.mean())) - 1); lut.append(np.clip(np.arange(256)[:, None] * np.clip(g, .88, 1.12), 0, 255).astype("u1").reshape(1, 256, 3))
    total = round(J["duration"] * FPS); out = M + ("/movie-tall.mp4" if J["tall"] else "/movie.mp4"); enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf", GRADE + "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", out + ".tmp.mp4"], stdin=subprocess.PIPE)
    old = None; done = 0
    for i in range(len(S)):
        r = reader(i); n = round(S[i]["end"] * FPS) - round(S[i]["start"] * FPS)
        for j in range(n):
            g = cv2.LUT(next(r), lut[i])
            if old is not None and j < tail:
                try: u = (j + 1) / (tail + 1); u = u * u * (3 - 2 * u); g = cv2.addWeighted(cv2.LUT(next(old), lut[i - 1]), 1 - u, g, u, 0)
                except StopIteration: pass
            enc.stdin.write(g.tobytes() if not g.flags["C_CONTIGUOUS"] else g.data); done += 1
        old = r
        if i % 10 == 9: say(f"  shot {i + 1} of {len(S)}")
    enc.stdin.close()
    if enc.wait(): raise SystemExit("ffmpeg stopped")
    os.replace(out + ".tmp.mp4", out); say(f"picture ready: {out}  {done / FPS:.2f} s, {sum(k == 'clip' for k, _ in src)} moving shots, {sum(k == 'still' for k, _ in src)} still ones with a slow camera")
    snd = a.sound or J["song"]
    if snd and os.path.exists(snd):
        f = M + "/movie - with sound.mp4"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-i", snd, "-map", "0:v", "-map", "1:a:0", "-c:v", "copy", "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,afade=t=out:st={max(0, J['duration'] - 1.2):.2f}:d=1.2", "-c:a", "aac", "-b:a", "320k", "-t", f"{J['duration']:.3f}", "-movflags", "+faststart", f], check=True); say("with sound:", f)
    if J["kind"] == "song": say("Karaoke words on top: mashtube.py render -p P  (it finds this film by itself)")


def main(argv):
    p = argparse.ArgumentParser(prog="mashtube.py movie", formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); p.add_argument("do", choices="new check jobs sheet cut".split()); p.add_argument("-p", "--project", default="mashtube_project")
    p.add_argument("--lyrics"); p.add_argument("--song"); p.add_argument("--idea"); p.add_argument("--length", type=float, default=60); p.add_argument("--style"); p.add_argument("--look", choices=[k for k in load(KIT + "/looks.json") if k[0] != "_"]); p.add_argument("--people"); p.add_argument("--title"); p.add_argument("--tall", action="store_true"); p.add_argument("--again", action="store_true")
    p.add_argument("--fast", action="store_true", help="4 steps instead of 20, needs the small turbo file"); p.add_argument("--pictures", choices=["klein", "sdxl"], default="klein", help="sdxl: no reference pictures, faces change from shot to shot, for a first idea only"); p.add_argument("--sound"); p.add_argument("--draft", action="store_true"); a = p.parse_args(argv); P = a.project; M = P + "/movie"
    for d in ("cast", "places", "frames", "clips"): os.makedirs(f"{M}/{d}", exist_ok=True)
    if a.do == "new": return new(a, P, M)
    if not os.path.exists(M + "/movie.json"): raise SystemExit("Start with: mashtube.py movie new -p P ...")
    J = load(M + "/movie.json")
    if a.do == "check": r = check(J); report(r); raise SystemExit(1 if any(x[0] == "FIX " for x in r) else 0)
    {"jobs": lambda: jobs(a, J, M), "sheet": lambda: sheet(J, M), "cut": lambda: cut(a, J, M)}[a.do]()
