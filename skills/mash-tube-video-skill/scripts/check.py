"""Quality gate. Before filming: is the plan varied and readable? After filming: is the file sound, bright enough, in time, loud enough? Every problem comes with its fix."""
import json, os, re, subprocess


def _run(*a): r = subprocess.run(a, capture_output=True, text=True); return r.stdout + r.stderr


def plan(S):
    """Problems that make a music video feel like a slide show."""
    out = []; add = lambda lvl, what, fix: out.append(dict(level=lvl, what=what, fix=fix)); sh = S["shots"]; L = S["lines"]; body = sh[1:-1] or sh
    if S.get("movie"): sh = body = []                    # the film was checked by movie.py
    for a, b in zip(sh, sh[1:]):
        if a["scene"] == b["scene"] and a["scene"] != "title": add("fix", f"scene {a['scene']} twice in a row at {b['start']} s", "choose another scene for one of them")
        if abs(a["end"] - b["start"]) > .05: add("fix", f"hole between shots at {a['end']} s", "make the shots touch")
    run = 1
    for a, b in zip(body, body[1:]):
        run = run + 1 if a.get("size") == b.get("size") else 1
        if run == 3: add("look", f"three shots of the same size around {b['start']} s", "change one to wide, medium or close")
    top, n = "", 0
    if body: top = max(set(s["scene"] for s in body), key=lambda k: sum(s["scene"] == k for s in body)); n = sum(s["scene"] == top for s in body)
    if len(body) > 8 and n / len(body) > .25: add("look", f"scene {top} is {n} of {len(body)} shots", "use its alternatives in words.json, or make a second picture")
    for s in body:
        if s["end"] - s["start"] > 9: add("look", f"shot {s['scene']} stays {s['end'] - s['start']:.1f} s at {s['start']} s", "split it on a beat")
    if sh and not any(s.get("size") == "hero" for s in sh): add("look", "no hero moment", "give the strongest line size hero")
    for a, b in zip(L, L[1:]):
        if b["start"] < a["end"] - .02: add("fix", f"lines overlap at {b['start']} s: {b['text']}", "end the first line earlier")
    if L and S["duration"] - S["outro"] < L[-1]["end"]: add("fix", "the thank-you card comes before the last word is sung", "make outro shorter in storyboard.json")
    for l in L:
        d = l["end"] - l["start"]
        if d < .5: add("look", f"line on screen only {d:.2f} s: {l['text']}", "check its time in the .srt")
        if len(l["text"]) / max(.1, d) > 21: add("look", f"too fast to read at {l['start']} s: {l['text']}", "split the line")
        w = l["words"]
        if any(b["start"] < a["start"] for a, b in zip(w, w[1:])): add("fix", f"words out of order: {l['text']}", "run srt again")
    return out


def film(path, S=None, audio=None):
    out = []; add = lambda lvl, what, fix: out.append(dict(level=lvl, what=what, fix=fix)); j = json.loads(_run("ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_type,width,height,avg_frame_rate,duration,pix_fmt", "-of", "json", path)); v = next(s for s in j["streams"] if s["codec_type"] == "video"); a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None); d = float(j["format"]["duration"])
    info = dict(file=os.path.basename(path), size=f"{v['width']}x{v['height']}", seconds=round(d, 2), megabytes=round(int(j["format"]["size"]) / 1e6), fps=v["avg_frame_rate"])
    if v["pix_fmt"] != "yuv420p": add("fix", "colour format " + v["pix_fmt"], "export as yuv420p, or phones will not play it")
    if not a: add("fix", "no sound", "run render again")
    elif abs(float(a["duration"]) - float(v["duration"])) > .25: add("fix", f"picture and sound differ by {abs(float(a['duration']) - float(v['duration'])):.2f} s", "run render again")
    t = _run("ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "ebur128=peak=true,silencedetect=n=-50dB:d=3", "-f", "null", "-"); m = re.findall(r"I:\s+(-?[\d.]+) LUFS", t); p = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", t); info["loudness"] = float(m[-1]) if m else None; info["peak"] = float(p[-1]) if p else None
    if m and not -15.5 <= float(m[-1]) <= -12.5: add("look", f"loudness {m[-1]} LUFS", "YouTube, Shorts, Reels and TikTok play at about -14")
    if p and float(p[-1]) > -.5: add("fix", f"sound peak {p[-1]} dB", "keep it under -1 dB")
    for s in re.findall(r"silence_start: ([\d.]+)", t):
        if 2 < float(s) < d - 5: add("look", f"silent from {s} s", "listen there")
    t = _run("ffmpeg", "-hide_banner", "-nostats", "-i", path, "-an", "-vf", "scale=320:-2,blackdetect=d=0.4:pix_th=0.06,freezedetect=n=0.0005:d=1.5", "-f", "null", "-")
    for x, y in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", t):
        if float(x) > 1.5 and float(y) < d - 1.8: add("fix", f"black picture {x} to {y} s", "look at that shot in storyboard.json")
    for s in re.findall(r"freeze_start: ([\d.]+)", t): add("look", f"picture stands still at {s} s", "give that shot movement")
    return info, out


def report(rows): return "\n".join(f"{'FIX ' if r['level'] == 'fix' else 'LOOK'} {r['what']}  ->  {r['fix']}" for r in rows) or "nothing to fix"


def sheet(path, out, n=12):
    d = float(_run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path).strip()); from PIL import Image; import io
    ims = [Image.open(io.BytesIO(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{d * (i + .5) / n:.2f}", "-i", path, "-frames:v", "1", "-vf", "scale=480:-2", "-f", "image2pipe", "-c:v", "mjpeg", "-q:v", "3", "-"], capture_output=True).stdout)) for i in range(n)]
    w, h = ims[0].size; c = 4 if w > h else 6; o = Image.new("RGB", (w * c, h * -(-n // c)))
    for i, m in enumerate(ims): o.paste(m, (w * (i % c), h * (i // c)))
    o.save(out, quality=88); return out
