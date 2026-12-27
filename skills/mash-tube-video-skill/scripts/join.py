"""Put an opening (and an ending) on a finished video, and move the subtitles with it. MASHWOOD CREATIONS

  python mashtube.py join opening.mp4 "Song - Karaoke.mp4" [ending.mp4] -o "Song - final.mp4" [--srt karaoke.srt]

The longest file sets the shape and the frame rate. Files without sound get silence.
"""
import argparse, json, re, subprocess


def probe(f):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate", "-of", "json", f], capture_output=True, text=True, check=True).stdout); v = next(s for s in j["streams"] if s["codec_type"] == "video")
    return dict(w=v["width"], h=v["height"], fps=v["r_frame_rate"], sound=any(s["codec_type"] == "audio" for s in j["streams"]), d=float(j["format"]["duration"]))


def shift(src, dst, by):
    def f(m): t = int(m[1]) * 3600000 + int(m[2]) * 60000 + int(m[3]) * 1000 + int(m[4]) + round(by * 1000); return f"{t // 3600000:02d}:{t // 60000 % 60:02d}:{t // 1000 % 60:02d},{t % 1000:03d}"
    t = open(src, encoding="utf-8-sig").read(); open(dst, "w", encoding="utf8").write(re.sub(r"(\d+):(\d\d):(\d\d)[,.](\d{3})", f, t))


def main(argv):
    p = argparse.ArgumentParser(prog="mashtube.py join", formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__); p.add_argument("files", nargs="+"); p.add_argument("-o", "--out", required=True); p.add_argument("--srt"); a = p.parse_args(argv)
    if len(a.files) < 2: p.error("give at least two videos")
    q = [probe(f) for f in a.files]; k = max(range(len(q)), key=lambda i: q[i]["d"]); m = q[k]; cmd = ["ffmpeg", "-v", "error", "-y"]; g = []
    for f in a.files: cmd += ["-i", f]
    for i, x in enumerate(q):
        g.append(f"[{i}:v:0]scale={m['w']}:{m['h']}:force_original_aspect_ratio=decrease,pad={m['w']}:{m['h']}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={m['fps']},format=yuv420p,trim=duration={x['d']:.3f},setpts=PTS-STARTPTS[v{i}]")
        g.append((f"[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=duration={x['d']:.3f}" if x["sound"] else f"anullsrc=r=48000:cl=stereo,atrim=duration={x['d']:.3f}") + f",asetpts=PTS-STARTPTS[a{i}]")
    g.append("".join(f"[v{i}][a{i}]" for i in range(len(q))) + f"concat=n={len(q)}:v=1:a=1[v][a]")
    subprocess.run(cmd + ["-filter_complex", ";".join(g), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", a.out], check=True)
    before = sum(x["d"] for x in q[:k]); print("done:", a.out, f"{sum(x['d'] for x in q):.1f} s, the main video starts at {before:.2f} s")
    if a.srt: o = a.out.rsplit(".", 1)[0] + ".srt"; shift(a.srt, o, before); print("subtitles moved:", o)
