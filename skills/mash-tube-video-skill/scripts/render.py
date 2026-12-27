"""Film the canvas: step its clock frame by frame, pipe JPEGs into ffmpeg, several browsers side by side."""
import base64, hashlib, json, os, shutil, subprocess, sys, time
from multiprocessing import Process

HERE = os.path.dirname(os.path.abspath(__file__))


def _browser(p):
    a = ["--allow-file-access-from-files", "--disable-dev-shm-usage"]
    for ch in ("chrome", "msedge", None):
        try: return p.chromium.launch(channel=ch, args=a) if ch else p.chromium.launch(args=a)
        except Exception: pass
    raise SystemExit("No Chrome found. Run: python -m playwright install chromium")


def _open(p, page, story):
    b = _browser(p); g = b.new_page(viewport=dict(width=1920, height=1080)); g.on("pageerror", lambda e: print("page error:", e, flush=True)); g.goto("file://" + os.path.abspath(page)); g.evaluate("d=>init(d)", story); return b, g


def _movie_frames(path, t, fps, n):
    """JPEG after JPEG from the finished film, starting at second t."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.4f}", "-i", path, "-an", "-vf", f"fps={fps}", "-frames:v", str(n), "-f", "image2pipe", "-c:v", "mjpeg", "-q:v", "2", "-"], stdout=subprocess.PIPE); b = b""; got = 0; last = None
    while got < n:
        d = p.stdout.read(1 << 18); b += d
        while (e := b.find(b"\xff\xd9")) >= 0 and got < n: last, b = b[:e + 2], b[e + 2:]; got += 1; yield last
        if not d: break
    p.stdout.close(); p.wait()
    while got < n and last: got += 1; yield last


def _show(g, jpg): g.evaluate("d=>movieFrame(d)", "data:image/jpeg;base64," + base64.b64encode(jpg).decode())


def _worker(story, page, jobs, done, fps, crf, preset, fn):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b, g = _open(p, page, story)
        while True:
            try: out, f0, f1 = jobs.get(timeout=1)
            except Exception: break
            t = out[:-4] + ".tmp.mp4"
            ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-maxrate", "14M", "-bufsize", "28M",
                                   "-threads", "1", "-g", str(fps * 2), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", t], stdin=subprocess.PIPE)
            back = _movie_frames(story["movie"], f0 / fps, fps, f1 - f0) if story.get("movie") else None
            for f in range(f0, f1):
                if back: _show(g, next(back))
                ff.stdin.write(base64.b64decode(g.evaluate(f"{fn}({f / fps})").split(",", 1)[1]))
            ff.stdin.close()
            if ff.wait(): raise SystemExit("ffmpeg failed on " + out)
            os.replace(t, out); done.put(f1 - f0)
        b.close()


def film(story, out, fps=30, workers=None, crf=19, preset="veryfast", page=None, fn="shotJpeg"):
    """Film in pieces of ten seconds. A piece that is ready is kept, so a stopped render goes on where it was."""
    from multiprocessing import Queue
    from playwright.sync_api import sync_playwright
    custom = page is not None; page = page or os.path.join(HERE, "../scenes/stage.html"); workers = workers or max(1, min(6, os.cpu_count() or 2)); a, z = story.get("span") or story.get("clip") or (0, story["duration"]); a, n = int(round(a * fps)), int(round((z - a) * fps))
    if not custom:
        with sync_playwright() as p: b, g = _open(p, page, story); say = g.evaluate("dry()"); b.close(); print(f"tested {say} pictures, all scenes draw", flush=True)
    code = b"".join(open(os.path.join(os.path.dirname(page), f), "rb").read() for f in sorted(os.listdir(os.path.dirname(os.path.abspath(page)))) if f.endswith((".js", ".html")))
    key = hashlib.sha1(code + json.dumps([story, fps, crf, preset], sort_keys=True).encode()).hexdigest()[:10]; D = out + ".pieces"; os.makedirs(D, exist_ok=True)
    for f in os.listdir(D):
        if not f.startswith(key): os.remove(os.path.join(D, f))
    step = fps * 10; cuts = [(os.path.join(D, f"{key}_{i:04d}.mp4"), a + s, a + min(n, s + step)) for i, s in enumerate(range(0, n, step))]; todo = [c for c in cuts if not os.path.exists(c[0])]; jobs, done = Queue(), Queue(); [jobs.put(c) for c in todo]; have = sum(c[2] - c[1] for c in cuts) - sum(c[2] - c[1] for c in todo)
    if have: print(f"  {have}/{n} frames were ready", flush=True)
    ps = [Process(target=_worker, args=(story, page, jobs, done, fps, crf, preset, fn)) for _ in range(min(workers, len(todo)))]; [p.start() for p in ps]; t0 = time.time(); new = 0
    while any(p.is_alive() for p in ps) or not done.empty():
        try: new += done.get(timeout=2)
        except Exception: continue
        print(f"  {have + new}/{n} frames, {new / (time.time() - t0):.1f} per second", flush=True)
    [p.join() for p in ps]
    if any(not os.path.exists(c[0]) for c in cuts): raise SystemExit("a render worker stopped, see the message above. Run the same command again: it continues where it stopped")
    with open(out + ".txt", "w") as f: f.writelines(f"file '{os.path.abspath(c[0])}'\n" for c in cuts)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", out + ".txt", "-c", "copy", out], check=True); os.remove(out + ".txt"); shutil.rmtree(D)


def mux(video, audio, out, srt=None, lang="ben", tags=None, clip=None):
    # -shortest would stop at the last subtitle and lose the ending
    d = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", video], capture_output=True, text=True, check=True).stdout.strip()
    a = ["ffmpeg", "-v", "error", "-y", "-i", video] + (["-ss", str(clip[0]), "-t", d] if clip else []) + ["-i", audio] + (["-i", srt] if srt else []) + ["-map", "0:v", "-map", "1:a"] + (["-map", "2:s", "-c:s", "mov_text", "-metadata:s:s:0", "language=" + lang] if srt else [])
    for k, v in (tags or {}).items(): a += ["-metadata", f"{k}={v}"]
    if clip: a += ["-af", f"afade=t=in:d=0.25,afade=t=out:st={max(0, float(d) - 1.2)}:d=1.2"]
    subprocess.run(a + ["-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-t", d, "-movflags", "+faststart", out], check=True)


def stills(story, times, out_dir, page=None, fn="shotJpeg", name="still_{:07.2f}.jpg", ask=None):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = _browser(p); g = b.new_page(viewport=dict(width=1920, height=1080)); g.on("pageerror", lambda e: print("page error:", e)); g.goto("file://" + os.path.abspath(page or os.path.join(HERE, "../scenes/stage.html"))); g.evaluate("d=>init(d)", story); r = []
        for t in times:
            if story.get("movie"): _show(g, next(_movie_frames(story["movie"], t, 24, 1)))
            if ask: r.append(g.evaluate(f"{ask}({t})")); continue
            f = os.path.join(out_dir, name.format(t)); open(f, "wb").write(base64.b64decode(g.evaluate(f"{fn}({t})").split(",", 1)[1])); r.append(f)
        b.close(); return r
