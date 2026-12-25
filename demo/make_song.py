"""Makes a short invented song, with its six parts, so the tuner can be shown without anyone's music.   python demo/make_song.py PROJECT_FOLDER      Credit: MASHWOOD CREATIONS"""
import json, os, sys
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "mash-tube-video-skill", "scripts"))
import tune
P = sys.argv[1]; os.makedirs(P + "/parts", exist_ok=True); SR = 44100; BPM = 112; beat = 60 / BPM; BEATS = 96; N = int((BEATS * beat + 1.5) * SR); T = np.arange(N) / SR; rng = np.random.default_rng(3)
f = lambda m: 440 * 2 ** ((m - 69) / 12)
def note(out, at, d, m, amp, kind):
    a = int(at * SR); n = min(int(d * SR), N - a); t = np.arange(n) / SR
    if n <= 0: return
    if kind == "voice": ph = 2 * np.pi * np.cumsum(f(m) * (1 + .006 * np.sin(2 * np.pi * 5.4 * t) * np.minimum(1, t * 4))) / SR; w = sum(np.sin(k * ph) * g for k, g in ((1, 1), (2, .55), (3, .5), (4, .22), (5, .12))); e = np.minimum(1, t / .05) * np.minimum(1, (d - t) / .09).clip(0)
    elif kind == "string": w = sum(np.sin(2 * np.pi * f(m) * k * t) * np.exp(-t * (2.2 + k)) / k for k in range(1, 9)); e = np.minimum(1, t / .004)
    else: w = np.sin(2 * np.pi * f(m) * t) + .35 * np.sin(4 * np.pi * f(m) * t); e = np.minimum(1, t / .01) * np.exp(-t * 2.4)
    out[a:a + n] += amp * w * e
S = {k: np.zeros(N) for k in ("lead", "back", "chorus", "music", "bass", "drums")}
LINES = ["নদীর ঘাটে নৌকা ভাসে", "চাঁদের আলো জলে হাসে", "হাটের পথে রঙিন চুড়ি", "দোলে দোলে মেঘের ঘুড়ি"]
TUNE = [62, 65, 67, 69, 67, 65, 64, 62, 65, 69, 72, 69, 67, 65, 64, 62]; lines = []
for v in range(2):
    for i, s in enumerate(LINES):
        b0 = 12 + v * 42 + i * 9; w = s.split(); words = []
        for j, x in enumerate(w): a = (b0 + j * 1.5) * beat; m = TUNE[(i * 4 + j) % 16]; note(S["lead"], a, 1.35 * beat, m, .20, "voice"); note(S["back"], a, 1.3 * beat, m - 5, .09 * (i % 2), "voice"); words.append(dict(text=x, start=round(a, 3), end=round(a + 1.35 * beat, 3)))
        lines.append(dict(text=s, start=words[0]["start"], end=words[-1]["end"], words=words))
        if i == 3: [note(S["chorus"], (b0 + 6) * beat, 2.6 * beat, m, .07, "voice") for m in (62, 65, 69)]
ROOT = [50, 50, 53, 48]
for b in range(BEATS):
    r = ROOT[(b // 6) % 4]; [note(S["music"], (b + k / 2) * beat, 1.2, r + 12 + [0, 7, 12, 15, 12, 7][(b * 2 + k) % 6], .13, "string") for k in (0, 1)]
    if b % 3 == 0: note(S["bass"], b * beat, 1.1, r - 12, .32, "bass")
    a = int(b * beat * SR); n = int(.28 * SR); t = np.arange(n) / SR; S["drums"][a:a + n] += (.5 * np.sin(2 * np.pi * (52 * t + 9 * (1 - np.exp(-t * 28)))) * np.exp(-t * 14) if b % 3 == 0 else .10 * rng.normal(size=n) * np.exp(-t * 55))
for k, x in S.items(): sf.write(f"{P}/parts/{k}.wav", np.stack([x, x], 1), SR)
sf.write(P + "/voice.wav", S["lead"] + S["back"] + S["chorus"], SR); sf.write(P + "/music.wav", np.stack([S["music"] + S["bass"] + S["drums"]] * 2, 1), SR)
json.dump(dict(bpm=BPM, taal="dadra", key=dict(pc=2, mode="minor"), beats=[round(b * beat, 4) for b in range(BEATS)]), open(P + "/song.json", "w")); json.dump(lines, open(P + "/lines.json", "w", encoding="utf8"), ensure_ascii=False)
json.dump(dict(bpm=96, taal="keherwa", key=dict(pc=6, mode="minor")), open(P + "/ref.json", "w")); print(tune.build(P, P + "/ref.json", "নদীর ঘাটে"))
