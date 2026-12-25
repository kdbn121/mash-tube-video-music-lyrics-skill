"""The people in the video come from pictures in one art style. This writes the picture list and connects finished pictures to the storyboard."""
import glob, json, os

HERE = os.path.dirname(os.path.abspath(__file__)); ART = json.load(open(os.path.join(HERE, "../scenes/pictures.json"), encoding="utf8"))
EXT = (".jpg", ".jpeg", ".png", ".webp")


def found(folder):
    return {os.path.splitext(f)[0].lower(): os.path.join(folder, f) for f in sorted(os.listdir(folder)) if f.lower().endswith(EXT)} if folder and os.path.isdir(folder) else {}


def needed(story): return list(dict.fromkeys(s["scene"] for s in story["shots"] if s["scene"] in ART["scenes"]))


def prompt(scene, first=False):
    who, what = ART["scenes"][scene]; c = " ".join(ART[k] + "." for k, q in (("girl", "g"), ("boy", "b")) if q in who or first)
    return f"Wide 16:9 illustration, {ART['style']}. {c} Scene: {what}. Faces and the main subject in the upper two thirds. No text, no letters, no border. Important: {ART['never']}."


def write_list(story, folder, out):
    have = found(folder); need = needed(story); miss = [n for n in need if n not in have]
    L = ["# Pictures this video needs", "", f"Ready: {len(need) - len(miss)} of {len(need)}. Put each picture in `{folder}` with the file name shown.", "", "For the same faces in every picture, make them all in one chat of one image maker. Attach your style picture to the first message and write: \"Use this picture only as the art style. Do not copy the person.\"", ""]
    for i, n in enumerate(miss): L += [f"## {n}.jpg", "```", prompt(n, i == 0), "```", ""]
    open(out, "w", encoding="utf8").write("\n".join(L)); return need, miss


def attach(story, folder, cache, models):
    """Connect pictures to shots. A shot whose scene has no picture borrows a close relative, never a childish drawing."""
    import living
    have = found(folder); info = {}
    for n, f in have.items(): info[n] = living.prepare(f, cache, models, flat=n in ART["scenes"] and ART["scenes"][n][0] == "" and n != "anklet")
    kin = {"smile": ["ribbon", "nolok", "gold"], "sit": ["maan"], "churi": ["gold", "haat"], "dance": ["swing", "ribbon", "dopati"], "river": ["ribbon", "swing", "haat"], "lonely": ["moon"], "title": ["dalim", "swing"], "nolok": ["gold"], "khopa": ["comb"], "ribbon": ["dopati"], "bird": ["dalim"], "comb": ["khopa"], "moon": ["swing"]}
    last = None; borrowed = {}
    names = list(have)
    for s in story["shots"]:
        n = s["scene"]; pick = n if n in have else next((k for k in kin.get(n, []) if k in have and k != last), None)
        if pick is None and names: pick = next((k for k in names if k != last), names[0])
        if pick:
            if pick != n: borrowed.setdefault(n, pick)
            s["picture"] = pick; last = pick
    used = {s["picture"] for s in story["shots"] if s.get("picture")}; return {n: living.pack(info[n], cache) for n in used}, borrowed
