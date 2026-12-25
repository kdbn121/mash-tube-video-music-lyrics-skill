"""Turn timed lyrics into a storyboard: one animated shot per sung line, music shots in the gaps, cuts on the beat."""
import json, os, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
WORDS = json.load(open(os.path.join(HERE, "../scenes/words.json"), encoding="utf8"))


def _n(s): return unicodedata.normalize("NFC", unicodedata.normalize("NFD", s)).lower()


def scene_for(text):
    t = _n(text); toks = t.replace(",", " ").split()
    for name, keys in WORDS["scenes"]:
        for k in map(_n, keys):
            if (" " in k and k in t) or any(w == k if len(k) < 3 else w.startswith(k) for w in toks): return name
    return None


def direct(shots, lines, loud=None):
    """Film grammar: sizes change from shot to shot and the strongest line gets a slightly longer push-in. Nothing sudden."""
    order = ["wide", "medium", "close", "medium", "wide", "close"]; hero = None
    if lines and loud:
        faces = [(s["start"], s["end"]) for s in shots if "line" in s and s["scene"] not in ("anklet", "khopa", "dalim", "image")]; late = [i for i, l in enumerate(lines) if l["start"] > lines[-1]["end"] * .45 and any(x - .3 <= l["start"] < y - .3 for x, y in faces)] or range(len(lines)); hero = lines[max(late, key=lambda i: loud[i])]["start"]
    k = 0; prev = None
    for i, s in enumerate(shots):
        s["size"] = "wide" if s["scene"] in ("title", "river", "bird") else order[k % len(order)]; k += 1
        if hero is not None and "line" in s and s["start"] - .3 <= hero < s["end"] - .3: s["size"] = "hero"; hero = None
        if i > 1 and s["scene"] != "title" and s["size"] == prev == shots[i - 2]["size"]: s["size"] = "medium"      # never three alike
        if s["size"] == prev and s["size"] != "wide": s["size"] = "wide" if prev != "wide" else "medium"
        prev = s["size"]


def build(lines, duration, bpm, first, title, subtitle="", facts="", brand="MASHWOOD CREATIONS", thanks="ধন্যবাদ", interlude="♪ মিউজিক ♪", images=None, loud=None, cta="লাইক  •  শেয়ার  •  সাবস্ক্রাইব"):
    beat = 60 / bpm; shots = []; used = {}; seen = {}; fill = 0; vf = 0
    title_end = min(9.0, max(4.0, lines[0]["start"] * .3)); outro = max(2.5, min(6.0, duration - lines[-1]["end"] - 1.0))     # the thank-you waits until the last word is sung
    snap = lambda t: first + round((t - first) / beat) * beat
    secs = [0]
    for a, b in zip(lines, lines[1:]): secs.append(secs[-1] + (b["start"] - a["end"] > 12))
    ns = secs[-1] + 1
    def mood(t, scene, sec):
        if scene in ("moon", "lonely"): return "night"
        if scene in ("dalim", "bird"): return "morning"
        if t > duration * .7: return "dusk"
        return ["day", "morning", "dusk", "night"][min(sec, 3)] if ns > 1 else ("day" if t < duration / 2 else "dusk")
    def add(scene, a, b, sec, **k):
        v = used.get(scene, 0); used[scene] = v + 1
        shots.append(dict(scene=scene, start=round(a, 3), end=round(b, 3), mood=mood(a, scene, sec), v=v, **k))
    def music(a, b, sec):
        nonlocal fill
        n = max(1, round((b - a) / (beat * 8))); cuts = [a] + [snap(a + (b - a) * i / n) for i in range(1, n)] + [b]
        for x, y in zip(cuts, cuts[1:]): add(WORDS["interlude"][fill % len(WORDS["interlude"])], x, y, sec); fill += 1
    add("title", 0, title_end, 0)
    t = title_end; lead = .12; pics = list(images or []); skip = False; times = {}
    near = lambda i: i + 1 < len(lines) and lines[i + 1]["start"] - lines[i]["end"] <= 2.6
    for i, l in enumerate(lines):
        if skip: skip = False; continue
        a = l["start"] - lead
        if a - t > 2.0: music(t, a - (beat if a - t > 6 else 0), secs[i]); t = shots[-1]["end"]
        shots[-1]["end"] = round(a, 3) if a - t <= 2.6 else shots[-1]["end"]
        # calm pace: two short lines share one shot. The picture shows the first line, and the second one when the pair comes back
        q, j = l, i
        if near(i) and lines[i + 1]["end"] - l["start"] < 6.4:
            k = l["text"] + lines[i + 1]["text"]; n = times.get(k, 0); times[k] = n + 1; j = i + 1; skip = True
            if n % 2: q = lines[j]
        b = lines[j + 1]["start"] - lead if near(j) else lines[j]["end"] + .3
        sc = scene_for(q["text"])
        if sc is None: sc = WORDS["verse_fill"][vf % len(WORDS["verse_fill"])]; vf += 1
        alt = WORDS["repeat"].get(sc)                     # a chorus that comes back gets a fresh picture
        if alt: sc, seen[sc] = alt[seen.get(sc, 0) % len(alt)], seen.get(sc, 0) + 1
        if pics and i % 3 == 1: add("image", a, b, secs[i], image=pics[(i // 3) % len(pics)])
        else: add(sc, a, b, secs[i])
        shots[-1]["line"] = l["text"] + (" / " + lines[j]["text"] if j > i else ""); t = b
    if duration - t > .5: music(t, duration, secs[-1])
    shots[-1]["end"] = round(duration, 3)
    if shots[-1]["end"] - shots[-1]["start"] > outro + 3: shots[-1]["end"] = round(duration - outro, 3); add("title", duration - outro, duration, secs[-1])
    elif "line" not in shots[-1]: shots[-1]["scene"] = "title"
    for x, y in zip(shots, shots[1:]): x["end"] = y["start"]
    direct(shots, lines, loud)
    return dict(title=title, subtitle=subtitle, facts=facts, brand=brand, thanks=thanks, cta=cta, interlude=interlude, duration=round(duration, 3), titleEnd=round(title_end, 2), outro=outro,
                beat=round(beat, 5), first=round(first, 4), style=dict(font="BD"), lines=lines, shots=shots)
