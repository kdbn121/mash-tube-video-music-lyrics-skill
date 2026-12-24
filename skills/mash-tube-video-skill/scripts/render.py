"""Film the canvas: step its clock frame by frame, pipe JPEGs into ffmpeg, several browsers side by side."""
import base64, json, os, subprocess, sys, time
from multiprocessing import Process

HERE = os.path.dirname(os.path.abspath(__file__))


def _browser(p):
    a = ["--allow-file-access-from-files", "--disable-dev-shm-usage"]
    for ch in ("chrome", "msedge", None):
        try: return p.chromium.launch(channel=ch, args=a) if ch else p.chromium.launch(args=a)
        except Exception: pass
    raise SystemExit("No Chrome found. Run: python -m playwright install chromium")


def _part(story, page, out, f0, f1, fps, crf, preset, fn):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = _browser(p); g = b.new_page(viewport=dict(width=1920, height=1080)); g.goto("file://" + os.path.abspath(page)); g.evaluate("d=>init(d)", story)
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
                               "-threads", "1", "-g", str(fps * 2), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", out], stdin=subprocess.PIPE)
        t0 = time.time()
        for f in range(f0, f1):
            ff.stdin.write(base64.b64decode(g.evaluate(f"{fn}({f / fps})").split(",", 1)[1]))
            if (f - f0) % 300 == 299: print(f"  {os.path.basename(out)}: {f - f0 + 1}/{f1 - f0} frames, {(f - f0 + 1) / (time.time() - t0):.1f} per second", flush=True)
        ff.stdin.close(); ff.wait(); b.close()


def film(story, out, fps=30, workers=None, crf=19, preset="veryfast", page=None, fn="shotJpeg"):
    page = page or os.path.join(HERE, "../scenes/stage.html"); workers = workers or max(1, min(6, os.cpu_count() or 2)); n = int(round(story["duration"] * fps))
    cut = [n * i // workers for i in range(workers + 1)]; parts = [f"{out}.part{i}.mp4" for i in range(workers)]
    ps = [Process(target=_part, args=(story, page, parts[i], cut[i], cut[i + 1], fps, crf, preset, fn)) for i in range(workers)]
    [p.start() for p in ps]; [p.join() for p in ps]
    if any(p.exitcode for p in ps): raise SystemExit("a render worker failed, see the message above")
    with open(out + ".txt", "w") as f: f.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", out + ".txt", "-c", "copy", out], check=True)
    for p in parts + [out + ".txt"]: os.remove(p)


def mux(video, audio, out, srt=None, lang="ben"):
    # -shortest would stop at the last subtitle and lose the ending
    d = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", video], capture_output=True, text=True, check=True).stdout.strip()
    a = ["ffmpeg", "-v", "error", "-y", "-i", video, "-i", audio] + (["-i", srt] if srt else []) + ["-map", "0:v", "-map", "1:a"] + (["-map", "2:s", "-c:s", "mov_text", "-metadata:s:s:0", "language=" + lang] if srt else [])
    subprocess.run(a + ["-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-t", d, "-movflags", "+faststart", out], check=True)


def stills(story, times, out_dir, page=None, fn="shotJpeg"):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = _browser(p); g = b.new_page(viewport=dict(width=1920, height=1080)); g.on("pageerror", lambda e: print("page error:", e)); g.goto("file://" + os.path.abspath(page or os.path.join(HERE, "../scenes/stage.html"))); g.evaluate("d=>init(d)", story); r = []
        for t in times:
            f = os.path.join(out_dir, f"still_{t:07.2f}.jpg"); open(f, "wb").write(base64.b64decode(g.evaluate(f"{fn}({t})").split(",", 1)[1])); r.append(f)
        b.close(); return r
