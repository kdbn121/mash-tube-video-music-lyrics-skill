"""Story film: a narrated film on any subject, one slow camera over one big board of photos, cards, maps and numbers, timed to the voice. MASHWOOD CREATIONS

  python mashtube.py film check                     what is installed, what is missing
  python mashtube.py film new my-film [--example]   start a project (a small explainer that already runs)
  python mashtube.py film beats -p P                P/beats.md, the table the user approves
  python mashtube.py film pictures search|category|get ...   free archive photos with their licence
  python mashtube.py film voice -p P                scratch voice, cut into lines, timed (three steps in one). --keep-takes uses the recordings in P/audio/takes
  python mashtube.py film prep -p P                 grade the pictures, build maps and the board
  python mashtube.py film look -p P --probe 2,5,9   one still for each second given (or --strip 3:8:12)
  python mashtube.py film make -p P [--size 1280x720]        film it, add sound effects and mix: P/out/final.mp4 [--music song.mp3]
  python mashtube.py film captions -p P             captions on the film (clean, no box) and an .srt
"""
import os, shutil, subprocess, sys

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "film", "scripts")


def run(name, *a):
    r = subprocess.run([sys.executable, f"{HERE}/{name}.py", *a], env={**os.environ, "PYTHONUTF8": "1"})     # utf8 so Bangla survives on Windows
    if r.returncode: raise SystemExit(r.returncode)


def take(a, *names):
    """Pull an option out of the list."""
    for n in names:
        if n in a: i = a.index(n); v = a[i + 1] if i + 1 < len(a) else sys.exit(f"{n} needs a value"); del a[i:i + 2]; return v


def main(argv):
    if not argv or argv[0] in ("-h", "--help"): return print(__doc__)
    do, a = argv[0], argv[1:]
    if do == "check": return run("check_setup")
    if do == "new": return run("new_project", *a)
    P = take(a, "-p", "--project")
    if not P: raise SystemExit("give the project folder: -p my-film")
    pj = ["--project", P]
    if do == "beats": return run("make_beats", *pj, *a)
    if do == "pictures": return run("fetch_commons", *a, *pj)
    if do == "voice":
        keep = "--keep-takes" in a; a = [x for x in a if x != "--keep-takes"]
        if not keep: run("tts_say", *pj, *a)
        run("split_takes", *pj); return run("build_narration", *pj)
    if do == "prep":
        if os.path.exists(P + "/map.json") and "doc.map(" in open(P + "/scene.py", encoding="utf8").read(): run("make_map", *pj)
        return run("prep_assets", *pj, *a)
    if do == "look": return run("render", *pj, *(a if "--size" in a else ["--size", "1280x720", *a]))
    if do == "make":
        size = take(a, "--size") or "1920x1080"; music = take(a, "--music"); os.makedirs(P + "/out", exist_ok=True)
        run("render", *pj, "--cues"); run("build_sfx", *pj); run("mix_soundtrack", *pj, *(["--music", music] if music else []))
        return run("render", *pj, "--size", size, "--out", "out/final.mp4", "--audio", "audio/mix.m4a", *a)
    if do == "captions":
        run("burn_captions", *pj, "--srt-only", "--out", "out/final.srt"); return run("burn_captions", *pj, "--video", "out/final.mp4", "--audio", "audio/mix.m4a", "--out", "out/final - captions.mp4", *a)
    print(__doc__); raise SystemExit(f"unknown: film {do}")
