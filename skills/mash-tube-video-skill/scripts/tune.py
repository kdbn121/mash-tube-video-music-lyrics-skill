"""The tuner: one page where the user changes loy, taal and scale while the song plays, and saves a choice. Same beat map and drums as match.py."""
import base64, io, json, os, subprocess
import numpy as np, soundfile as sf
import beats as B, match as M

HERE = os.path.dirname(os.path.abspath(__file__)); VER = "1.3"
b64 = lambda b: base64.b64encode(b).decode()


def mp3(path): return b64(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ar", "44100", "-b:a", "128k", "-f", "mp3", "-"], capture_output=True, check=True).stdout)


def wav(x):
    f = io.BytesIO(); sf.write(f, np.clip(x, -1.5, 1.5) / 1.5, M.SR, format="WAV", subtype="PCM_16"); return b64(f.getvalue())


def build(P, ref=None, title="My song"):
    if not os.path.exists(P + "/song.json"): raise SystemExit("Run match (or make) on this song first, so its beat and scale are known.")
    s = json.load(open(P + "/song.json", encoding="utf8")); L = json.load(open(P + "/lines.json", encoding="utf8")) if os.path.exists(P + "/lines.json") else []
    r = json.load(open(ref, encoding="utf8")) if ref else None; A = B.taals(); sam = M.find_sam(L, s["beats"]); m, sr = sf.read(P + "/music.wav", always_2d=True); e = M.level(m, sr); d = len(m) / sr
    own = next(t for t in A["taals"] if t["id"] == s["taal"]); med = float(np.median(np.diff(s["beats"])))
    g = M.theka(own, A["hits"], d, s["beats"][0], 60 / med, s["key"]["pc"], sam, lambda t: float(np.interp(t * 20, np.arange(len(e)), e)))
    k = lambda q: dict(bpm=q["bpm"], taal=q["taal"], pc=q["key"]["pc"], mode=q["key"]["mode"])
    D = dict(title=title, seconds=round(d, 3), song=dict(k(s), pulse=B.TAAL[s["taal"]]["pulse"]), ref=k(r) if r else None, beats=s["beats"], sam=sam, taals=A, level=[int(round(float(x) * 100)) for x in e],
             drum=round(float(1.5 * np.sqrt((m ** 2).mean()) / (np.sqrt((g ** 2).mean()) + 1e-9)), 4), lines=[[l["start"], l["end"], [[w["start"], w["text"]] for w in l["words"]]] for l in L],
             strokes={n: wav(x) for n, x in dict(b1=M.bayan(1), b6=M.bayan(.6), ge=M.bayan(1.6, .2), na=M.dayan(330, "na"), tin=M.dayan(330, "tin"), ti=M.dayan(330, "ti"), sh=M.shaker()).items()},
             audio=dict(music=mp3(P + "/music.wav"), voice=mp3(P + "/voice.wav")), local=True)
    rd = lambda *p: open(os.path.join(HERE, "..", *p), encoding="utf8").read(); t = rd("scenes", "tune.html")
    for a, c in (("__FONT__", b64(open(os.path.join(HERE, "..", "fonts", "BalooDa2.ttf"), "rb").read())), ("__VER__", VER), ("__STRETCH__", rd("scenes", "stretch.js").replace("</script", "<\\/script")), ("__DATA__", json.dumps(D, ensure_ascii=False).replace("</", "<\\/"))): t = t.replace(a, c, 1)
    f = P + "/tuner.html"; open(f, "w", encoding="utf8").write(t); return f


def serve(P, page, say, port=8765):
    """Only for this computer: the Save button writes P/choice.json."""
    import http.server, webbrowser
    ok = (f"127.0.0.1:{port}", f"localhost:{port}")
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            b = open(page, "rb").read() if self.path == "/" else b""; self.send_response(200 if b else 404); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(b)
        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0)); good = self.path == "/save" and self.headers.get("Host") in ok and self.headers.get("Origin", "").split("//")[-1] in ok and n < 5000
            if good:
                try: c = json.loads(self.rfile.read(n)); c = {k: c[k] for k in ("name", "song", "bpm", "semitones", "key", "taal", "tabla", "sam")}; json.dump(c, open(P + "/choice.json", "w", encoding="utf8"), ensure_ascii=False, indent=1); say("saved", P + "/choice.json")
                except Exception: good = False
            self.send_response(200 if good else 400); self.end_headers()
        def log_message(self, *a): pass
    say(f"open http://127.0.0.1:{port}  (Ctrl+C to stop)"); webbrowser.open(f"http://127.0.0.1:{port}"); http.server.ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
