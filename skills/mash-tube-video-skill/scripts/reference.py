"""Understand a reference link or file: loy, taal, scale, captions, look. Numbers are kept, the media is not."""
import glob, json, os, shutil, subprocess, sys, tempfile
import beats as B


def _ytdlp(args):
    exe = [sys.executable, "-m", "yt_dlp"]
    return subprocess.run(exe + args, capture_output=True, text=True)


def study(src, out_dir, lang="bn", frames=True):
    os.makedirs(out_dir, exist_ok=True); info = {}; tmp = tempfile.mkdtemp()
    try:
        if os.path.exists(src): media = src; info = dict(title=os.path.basename(src))
        else:
            r = _ytdlp(["--no-playlist", "-f", "bv*[height<=480]+ba/b[height<=480]/b", "--merge-output-format", "mp4", "--write-info-json", "--write-subs", "--write-auto-subs", "--sub-langs", f"{lang}.*,{lang},en", "--sub-format", "vtt/srt/best", "-o", tmp + "/ref.%(ext)s", src])
            m = [f for f in glob.glob(tmp + "/ref.*") if f.rsplit(".", 1)[-1] in ("mp4", "mkv", "webm", "m4a", "mp3", "opus")]
            if not m: raise SystemExit("Could not open the link from this computer.\n" + r.stderr[-500:] + "\nUse the browser probe instead: references/browser-probe.md (measures the numbers while the video plays), then pass --ref ref.json")
            media = m[0]; j = glob.glob(tmp + "/*.info.json")
            if j: d = json.load(open(j[0], encoding="utf8")); info = {k: d.get(k) for k in ("title", "uploader", "webpage_url", "description", "tags")}
            for f in glob.glob(tmp + "/*.vtt") + glob.glob(tmp + "/*.srt"): shutil.copy(f, os.path.join(out_dir, os.path.basename(f)))
        a = B.analyse(media); a.pop("beats"); a.update(info=info, source=src)
        if frames:
            for i in range(6): subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a["seconds"] * (i + .5) / 6), "-i", media, "-frames:v", "1", "-vf", "scale=960:-2", f"{out_dir}/look_{i + 1}.jpg"])
        json.dump(a, open(out_dir + "/ref.json", "w", encoding="utf8"), ensure_ascii=False, indent=1); return a
    finally: shutil.rmtree(tmp, ignore_errors=True)


def sound(link, tmp):
    """Sound of a link into a temporary folder, for measuring only. The caller deletes it."""
    r = _ytdlp(["--no-playlist", "-f", "ba/b", "--write-info-json", "-o", tmp + "/snd.%(ext)s", link]); m = [f for f in glob.glob(tmp + "/snd.*") if not f.endswith(".json")]
    if not m: raise SystemExit("Could not open the link from this computer.\n" + r.stderr[-400:] + "\nGive the song file instead, or use references/browser-probe.md for loy, taal and scale.")
    j = glob.glob(tmp + "/*.info.json"); d = json.load(open(j[0], encoding="utf8")) if j else {}
    return m[0], {k: d.get(k) for k in ("title", "uploader", "description", "tags")}


def find_lyrics(artist, title, seconds=None):
    """Free lyric services: LRCLIB (often has times) then lyrics.ovh. Returns (text, is_timed) or None."""
    import urllib.parse, urllib.request
    def get(u):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "mash-tube-video-skill"}), timeout=15))
        except Exception: return None
    q = urllib.parse.quote
    for d in get(f"https://lrclib.net/api/search?artist_name={q(artist)}&track_name={q(title)}") or []:
        if d.get("syncedLyrics") and (not seconds or abs((d.get("duration") or 0) - seconds) < 4): return d["syncedLyrics"], True
        if d.get("plainLyrics"): return d["plainLyrics"], False
    d = get(f"https://api.lyrics.ovh/v1/{q(artist)}/{q(title)}")
    return (d["lyrics"], False) if d and d.get("lyrics") else None
