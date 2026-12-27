"""Ready camera moves, titles and transitions: 124 cards with working code. Finds a card, prints it, starts a small Remotion project with it, films it. MASHWOOD CREATIONS

  python mashtube.py shot list [word] [--all]       calm cards; --all also shows the strong ones (flash, shake, neon, hard hits)
  python mashtube.py shot read NAME                 the whole card: numbers, timing, known mistakes
  python mashtube.py shot new NAME [NAME...] -p P   P/shots with the code of these cards, ready to change
  python mashtube.py shot stills -p P [--at 30,90]  pictures of every shot at these frames
  python mashtube.py shot film -p P [--only Part]   one MP4 for each shot in P/shots/out
  python mashtube.py shot full                      the complete original project (Ink Press template, workbench), needs git
"""
import argparse, glob, json, os, shutil, subprocess

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shots")
REPO, PIN = "https://github.com/Vincentwei1021/video-shotcraft.git", "ab34074c46f78e9bce3ea8455203d5c684f136eb"
V = "4.0.484"
PACK = dict(name="mash-shots", private=True, dependencies={"@remotion/cli": V, "@remotion/motion-blur": V, "react": "19.2.7", "react-dom": "19.2.7", "remotion": V}, devDependencies={"@types/react": "19.2.17", "typescript": "6.0.3"})


def index(): return json.load(open(HERE + "/index.json", encoding="utf8"))


def card(name):
    c = next((c for c in index() if c["name"] == name), None)
    if not c:
        near = [x["name"] for x in index() if any(w in x["name"] for w in name.split("-") if len(w) > 3)]
        raise SystemExit(f"No card called {name}." + (f" Close: {', '.join(near[:8])}" if near else " See: mashtube.py shot list"))
    return c


def text(c):
    t = open(f"{HERE}/cards/{c['group']}.md", encoding="utf8").read(); a = t.index(f"<!-- card: {c['name']} -->"); b = t.find("<!-- card: ", a + 9)
    return t[a:b if b > 0 else None].split("\n", 1)[1]


def new(names, D):
    got = json.load(open(D + "/shots.json", encoding="utf8")) if os.path.exists(D + "/shots.json") else []
    for n in names:
        c = card(n)
        if n not in [g["name"] for g in got]: got.append(dict(name=n, demo=c["demo"], parts=c["parts"]))
        if not c["calm"]: print(f"note: {n} is a strong effect (flash, shake, neon or hard hit). House style is calm: use it only when the user asked for it.")
    os.makedirs(D + "/public/textures/live", exist_ok=True); os.makedirs(D + "/src", exist_ok=True); want = tuple(g["demo"] + "/" for g in got) + ("demos/_fixtures/", "demos/_textures/", "assets/lib/")
    for f in ["shared"] + sorted({g["demo"].split("/")[1] for g in got}):       # code/GROUP.json holds every file of the group: path -> lines
        for i, lines in json.load(open(f"{HERE}/code/{f}.json", encoding="utf8")).items():
            out = f"{D}/src/{i}"
            if not i.startswith(want) or os.path.exists(out): continue             # never write over the user's changes
            os.makedirs(os.path.dirname(out), exist_ok=True); open(out, "w", encoding="utf8", newline="\n").write("\n".join(lines))
    for f in os.listdir(HERE + "/pictures"):
        if not os.path.exists(f"{D}/public/textures/live/{f}"): shutil.copyfile(f"{HERE}/pictures/{f}", f"{D}/public/textures/live/{f}")
    parts = [(g, p, d) for g in got for p, d in g["parts"]]
    root = ["import React from 'react';", "import { Composition, registerRoot } from 'remotion';"] + [f"import {{ {p}, {d} }} from './{g['demo']}/{p}';" for g, p, d in parts]
    root += ["const Root: React.FC = () => (<>"] + [f'  <Composition id="{p}" component={{{p}}} durationInFrames={{{d}}} fps={{30}} width={{1920}} height={{1080}} />' for _, p, d in parts] + ["</>);", "registerRoot(Root);"]
    open(D + "/src/index.tsx", "w", encoding="utf8").write("\n".join(root) + "\n"); json.dump(got, open(D + "/shots.json", "w", encoding="utf8"), indent=1)
    if not os.path.exists(D + "/package.json"): json.dump(PACK, open(D + "/package.json", "w"), indent=1)
    if not os.path.exists(D + "/tsconfig.json"): json.dump(dict(compilerOptions=dict(target="ES2022", module="ESNext", moduleResolution="bundler", jsx="react-jsx", strict=True, noEmit=True, skipLibCheck=True, resolveJsonModule=True, esModuleInterop=True, lib=["ES2022", "DOM"])), open(D + "/tsconfig.json", "w"), indent=1)
    print("ready:", D, "\nparts:", ", ".join(p for _, p, _ in parts), "\nNow read each card, change the words, colours and pictures in src/demos, then: shot stills")


def browser():
    """A browser that is already here, so nothing extra is downloaded."""
    b = os.environ.get("REMOTION_BROWSER_EXECUTABLE")
    if b: return ["--browser-executable=" + b]
    for r in (os.environ.get("PLAYWRIGHT_BROWSERS_PATH", ""), "/opt/pw-browsers", os.path.expanduser("~/.cache/ms-playwright"), os.path.expanduser("~/AppData/Local/ms-playwright"), os.path.expanduser("~/Library/Caches/ms-playwright")):
        f = [x for x in sorted(glob.glob(r + "/chromium_headless_shell-*/*/*headless*shell*")) if r and os.path.basename(x) in ("headless_shell", "chrome-headless-shell", "headless_shell.exe", "chrome-headless-shell.exe")]
        if f: return ["--browser-executable=" + f[-1]]
    return []


def remotion(D, *a):
    npx = shutil.which("npx")
    if not npx: raise SystemExit("Shots need Node.js 18 or newer: https://nodejs.org")
    if not os.path.isdir(D + "/node_modules"): print("first time: installing Remotion (about 400 MB)", flush=True); subprocess.run([shutil.which("npm"), "install", "--no-audit", "--no-fund"], cwd=D, check=True)
    r = subprocess.run([npx, "remotion", *a, *browser(), "--log=error"], cwd=D)
    if r.returncode: raise SystemExit("Remotion stopped, see the lines above.")


def main(argv):
    p = argparse.ArgumentParser(prog="mashtube.py shot", formatter_class=argparse.RawDescriptionHelpFormatter, description=__doc__)
    p.add_argument("do", choices="list read new stills film full".split()); p.add_argument("names", nargs="*"); p.add_argument("-p", "--project", default="mashtube_project"); p.add_argument("--all", action="store_true"); p.add_argument("--at", default="30,75"); p.add_argument("--only"); a = p.parse_args(argv); D = os.path.abspath(a.project) + "/shots"
    if a.do == "list":
        q = " ".join(a.names).lower(); g = None
        for c in index():
            if (c["calm"] or a.all) and all(w in (c["name"] + c["group"] + c["what"]).lower() for w in q.split()):
                if c["group"] != g: g = c["group"]; print(f"\n[{g}]")
                print(f"  {c['name']}{'' if c['calm'] else '  (STRONG)'}: {c['what']}")
        return
    if a.do == "full":
        if os.path.exists("video-shotcraft"): raise SystemExit("The folder video-shotcraft is already here.")
        subprocess.run(["git", "clone", "-q", REPO, "video-shotcraft"], check=True); subprocess.run(["git", "-C", "video-shotcraft", "checkout", "-q", PIN], check=True); return print("video-shotcraft/ is ready. Start with template/TEMPLATE.md")
    if a.do in ("read", "new") and not a.names: p.error("give a card name")
    if a.do == "read": return print("\n\n".join(text(card(n)) for n in a.names))
    if a.do == "new": return new(a.names, D)
    if not os.path.exists(D + "/shots.json"): raise SystemExit("Start with: mashtube.py shot new NAME -p P")
    parts = [x for g in json.load(open(D + "/shots.json", encoding="utf8")) for x, _ in g["parts"] if not a.only or x in a.only.split(",")]
    for x in parts:
        if a.do == "film": remotion(D, "render", "src/index.tsx", x, f"out/{x}.mp4", "--crf=17", "--pixel-format=yuv420p"); print("done:", f"{D}/out/{x}.mp4", flush=True)
        else:
            for t in a.at.split(","): remotion(D, "still", "src/index.tsx", x, f"out/{x}-{int(t):04d}.png", f"--frame={int(t)}"); print("look at:", f"{D}/out/{x}-{int(t):04d}.png", flush=True)
