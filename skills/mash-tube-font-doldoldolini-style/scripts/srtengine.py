"""SRT engine: Bangla-first lyric timing.

align()      : you have the words  -> exact word times (CTC forced alignment, Viterbi)
transcribe() : you have no words   -> words + times (greedy CTC, or faster-whisper when installed)

Uses the Omnilingual ASR 300M CTC model (Apache-2.0, 1600+ languages, reads Bangla script).
"""
import functools, os, re, unicodedata
import numpy as np

SR = 16000
STRIDE = 320          # model emits one frame per 20 ms


def norm(s):
    """One spelling per letter: NFC leaves ড় ঢ় য় as letter+nukta, which is what the model writes."""
    s = unicodedata.normalize("NFC", s)
    return s.replace("\u09dc", "\u09a1\u09bc").replace("\u09dd", "\u09a2\u09bc").replace("\u09df", "\u09af\u09bc") \
            .replace("\u200c", "").replace("\u200d", "").replace("\ufeff", "")


def clusters(word):
    """Split a word into what a reader sees as letters (conjuncts and vowel signs stay whole)."""
    out = []
    for ch in unicodedata.normalize("NFC", word):
        cat = unicodedata.category(ch)
        if out and (cat in ("Mn", "Mc") or out[-1].endswith("\u09cd") or out[-1].endswith("\u094d") or ch in "\u200c\u200d"):
            out[-1] += ch
        else:
            out.append(ch)
    return out


@functools.lru_cache(1)
def _model(path):
    import onnxruntime as ort
    so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count() or 2
    s = ort.InferenceSession(path + "/model.int8.onnx", so, providers=["CPUExecutionProvider"])
    tok = {}
    for line in open(path + "/tokens.txt", encoding="utf8"):
        line = line.rstrip("\n")
        t, i = line.rsplit(" ", 1)
        tok[t if t else " "] = int(i)
    return s, tok


RANGES = {"bn": ("\u0980", "\u09fe"), "as": ("\u0980", "\u09fe"), "hi": ("\u0900", "\u097f"), "ne": ("\u0900", "\u097f"), "mr": ("\u0900", "\u097f"),
          "ar": ("\u0600", "\u06ff"), "ur": ("\u0600", "\u06ff"), "fa": ("\u0600", "\u06ff"), "ta": ("\u0b80", "\u0bff"), "te": ("\u0c00", "\u0c7f"),
          "pa": ("\u0a00", "\u0a7f"), "gu": ("\u0a80", "\u0aff"), "ml": ("\u0d00", "\u0d7f"), "kn": ("\u0c80", "\u0cff"), "ru": ("\u0400", "\u04ff"),
          "th": ("\u0e00", "\u0e7f"), "ko": ("\uac00", "\ud7a3"), "zh": ("\u4e00", "\u9fff"), "en": ("a", "z")}


def guess_lang(text):
    """Script of the lyrics decides which letters the model may use."""
    best = "latin"; n = 0
    for k, (a, b) in RANGES.items():
        c = sum(a <= ch <= b for ch in text.lower())
        if c > n: best, n = k, c
    return best


def emissions(wav16, path, lang="bn", win=30.0, pad=3.0):
    """Log-probabilities for the whole song, in overlapping windows, limited to the script of the language."""
    s, tok = _model(path)
    a, b = RANGES.get(lang, ("a", "\u024f"))
    allow = np.zeros(len(tok), bool); allow[0] = True
    for t, i in tok.items():
        if i > 3 and (t == " " or (len(t) == 1 and (a <= t.lower() <= b or (lang not in RANGES and t.isalpha() and t < "\u0250")))): allow[i] = True
    W, P = int(win * SR), int(pad * SR)
    step = W - 2 * P
    total = len(wav16) // STRIDE
    out = None
    a = 0
    while a < len(wav16):
        lo = max(0, a - P)
        x = wav16[lo:a + step + P].astype("f")
        if len(x) < SR:
            x = np.pad(x, (0, SR - len(x)))
        z = (x - x.mean()) / (x.std() + 1e-5)
        lg = s.run(None, {"x": z[None]})[0][0]
        lg = np.where(allow, lg, -40.0)
        lg = lg - lg.max(-1, keepdims=True)
        lp = lg - np.log(np.exp(lg).sum(-1, keepdims=True))
        if out is None:
            out = np.full((total + 1, lp.shape[1]), -20.0, "f"); out[:, 0] = 0
        f0 = lo // STRIDE; skip = (a - lo) // STRIDE; n = step // STRIDE
        seg = lp[skip:skip + n]
        e = min(f0 + skip + len(seg), len(out))
        out[f0 + skip:e] = seg[:e - f0 - skip]
        a += step
    return out, tok


def greedy(lp, tok):
    inv = {v: k for k, v in tok.items()}
    ids = lp.argmax(1); prev = -1; words = []; cur = ""; st = en = 0
    for t, i in enumerate(ids):
        if i != prev and i > 3:
            c = inv[i]
            if c.strip() == "" or c == "\u2581":
                if cur: words.append([cur, st * .02, en * .02]); cur = ""
            else:
                if not cur: st = t
                cur += c
        if i > 3: en = t + 1
        prev = i
    if cur: words.append([cur, st * .02, en * .02])
    return words


def _viterbi(lp, ids, blank, gate):
    """CTC forced alignment. gate[t] is an extra cost for placing letters where nobody sings."""
    T, L = len(lp), len(ids)
    S = 2 * L + 1
    lab = np.full(S, blank); lab[1::2] = ids
    em = lp[:, lab].copy()
    em[:, 1::2] -= gate[:, None]
    same = np.zeros(S, bool)
    same[3::2] = lab[3::2] == lab[1:-2:2]
    skip_ok = np.zeros(S, bool); skip_ok[3::2] = True; skip_ok &= ~same; skip_ok[1] = True
    D = np.full(S, -1e9); D[0] = em[0, 0]; D[1] = em[0, 1]
    bp = np.zeros((T, S), np.int8)
    for t in range(1, T):
        a = D; b = np.concatenate([[-1e9], D[:-1]])
        c = np.where(skip_ok, np.concatenate([[-1e9, -1e9], D[:-2]]), -1e9)
        m = np.stack([a, b, c]); k = m.argmax(0)
        bp[t] = k; D = m[k, np.arange(S)] + em[t]
    s = S - 1 if D[-1] > D[-2] else S - 2
    path = np.zeros(T, int)
    for t in range(T - 1, -1, -1):
        path[t] = s; s -= int(bp[t, s])
    return path, float(max(D[-1], D[-2]))


def align(vocals16, lines, model_dir, lang=None, drop_unsung=True, report=None):
    """lines: list of lyric lines. Returns [{text,start,end,score,words:[{text,start,end}]}]."""
    lang = lang or guess_lang(" ".join(lines))
    lp, tok = emissions(vocals16, model_dir, lang)
    n = len(lp)
    r = np.array([np.sqrt(np.mean(vocals16[i * STRIDE:(i + 1) * STRIDE] ** 2)) if (i + 1) * STRIDE <= len(vocals16) else 0 for i in range(n)])
    k = np.ones(15) / 15
    r = np.convolve(r, k, "same"); ref = np.percentile(r, 90) + 1e-9
    gate = np.where(r < ref * .06, 6.0, 0.0)
    # let every letter keep a floor so a sung, stretched vowel never breaks the path
    em = np.maximum(lp, -12.0)

    def run(ls):
        ids, own, words = [], [], []
        for li, line in enumerate(ls):
            for w in line.split():
                wi = len(words); words.append((li, w))
                for ch in norm(w).lower():
                    if ch in tok and tok[ch] > 3:
                        ids.append(tok[ch]); own.append(wi)
        path, total = _viterbi(em, np.array(ids), 0, gate)
        return path, total, ids, own, words

    path, total, ids, own, words = run(lines)
    # A line written twice in a row is often sung once. Test it: a clearly better path without it wins.
    dropped = []
    k = 1
    while drop_unsung and k < len(lines):
        if lines[k] == lines[k - 1]:
            t2 = lines[:k] + lines[k + 1:]
            r2 = run(t2)
            if r2[1] > total + 25:
                dropped.append(lines[k]); lines = t2; path, total, ids, own, words = r2; continue
        k += 1
    first, last, sc = {}, {}, {}
    for t, s in enumerate(path):
        if s % 2:
            w = own[(s - 1) // 2]
            first.setdefault(w, t); last[w] = t
            sc.setdefault(w, []).append(lp[t, ids[(s - 1) // 2]])
    if report is not None: report["dropped"] = dropped
    out = [dict(text=l, words=[]) for l in lines]
    order = sorted(first)
    for q, w in enumerate(order):
        li, txt = words[w]
        a = first[w] * .02
        nxt = first[order[q + 1]] * .02 if q + 1 < len(order) else n * .02
        b = last[w] * .02 + .04
        # a first letter left hanging before a music break: start where the voice comes back in
        if nxt - a > 1.0:
            i0, i1 = first[w], int(nxt / .02)
            quiet = np.where(r[i0:i1] < ref * .12)[0]
            if len(quiet) > 25 and i1 - (i0 + quiet[-1]) > 20:
                on = round((i0 + int(quiet[-1]) + 1) * .02, 2)
                if (on - a) > .5 and (first[w] == 0 or r[max(0, first[w] - 5):first[w] + 15].mean() < ref * .5 or lp[last[w], ids[own.index(w)]] < -3): a = on; b = max(b, a + .1)
        # a held note belongs to the word: extend while the voice is still sounding
        t = int(b / .02)
        while t < n and t * .02 < nxt - .02 and r[t] > ref * .12 and t * .02 - b < 2.5: t += 1
        out[li]["words"].append(dict(text=txt, start=round(a, 3), end=round(max(t * .02, a + .12), 3), score=round(float(np.mean(sc[w])), 2)))
    for l in out:
        if l["words"]:
            l["start"], l["end"] = l["words"][0]["start"], l["words"][-1]["end"]
            l["score"] = round(float(np.mean([w["score"] for w in l["words"]])), 2)
    return [l for l in out if l["words"]]


def transcribe(vocals16, model_dir, lang="bn", gap=.7, max_words=6):
    lp, tok = emissions(vocals16, model_dir, lang)
    ws = greedy(lp, tok); lines = []; cur = []
    for w in ws:
        if cur and (w[1] - cur[-1][2] > gap or len(cur) >= max_words): lines.append(cur); cur = []
        cur.append(w)
    if cur: lines.append(cur)
    return [dict(text=" ".join(w[0] for w in l), start=l[0][1], end=l[-1][2], score=0,
                 words=[dict(text=w[0], start=w[1], end=w[2], score=0) for w in l]) for l in lines]


# ---------- files ----------
def _t(x, sep=","):
    ms = int(round(max(0, x) * 1000)); return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}{sep}{ms%1000:03}"


def write_srt(lines, path):
    with open(path, "w", encoding="utf-8-sig", newline="\r\n") as f:
        for i, l in enumerate(lines, 1):
            f.write(f"{i}\n{_t(l['start'])} --> {_t(l['end'])}\n{l['text']}\n\n")


def write_vtt(lines, path):
    with open(path, "w", encoding="utf8") as f:
        f.write("WEBVTT\n\n")
        for l in lines: f.write(f"{_t(l['start'],'.')} --> {_t(l['end'],'.')}\n{l['text']}\n\n")


def write_lrc(lines, path):
    """Enhanced LRC with a time for every word."""
    g = lambda x: f"{int(x//60):02}:{x%60:05.2f}"
    with open(path, "w", encoding="utf8") as f:
        for l in lines:
            f.write(f"[{g(l['start'])}]" + " ".join(f"<{g(w['start'])}>{w['text']}" for w in l["words"]) + f" <{g(l['end'])}>\n")


def read_srt(path):
    txt = open(path, encoding="utf-8-sig").read().replace("\r", "")
    p = lambda s: sum(float(a) * b for a, b in zip(s.replace(",", ".").split(":"), (3600, 60, 1)))
    out = []
    for m in re.finditer(r"([\d:]+[,.]\d+) --> ([\d:]+[,.]\d+)[^\n]*\n(.+?)(?:\n\n|\Z)", txt, re.S):
        a, b, t = p(m[1]), p(m[2]), " ".join(m[3].split())
        ws = t.split(); n = [max(1, len(clusters(w))) for w in ws]; tot = sum(n); x = a; W = []
        for w, k in zip(ws, n):
            d = (b - a) * k / tot; W.append(dict(text=w, start=round(x, 3), end=round(x + d, 3), score=0)); x += d
        out.append(dict(text=t, start=a, end=b, score=0, words=W))
    return out


def read_lyrics(path):
    raw = open(path, encoding="utf-8-sig").read().replace("\r", "")
    keep = []
    for l in raw.split("\n"):
        l = " ".join(l.split())
        if l and not re.fullmatch(r"[\[(].*[\])]", l): keep.append(l)
    return keep


# ---------- second pass: is each line really what the singer sings? ----------
def _lp_clip(x, path, lang):
    s, tok = _model(path)
    a, b = RANGES.get(lang, ("a", "\u024f"))
    allow = np.zeros(len(tok), bool); allow[0] = True
    for t, i in tok.items():
        if i > 3 and (t == " " or (len(t) == 1 and (a <= t.lower() <= b or (lang not in RANGES and t.isalpha() and t < "\u0250")))): allow[i] = True
    z = np.concatenate([np.zeros(SR // 2), x, np.zeros(SR // 2)]).astype("f"); z = (z - z.mean()) / (z.std() + 1e-6)
    lg = np.where(allow, s.run(None, {"x": z[None]})[0][0], -40.0)
    lg = lg - lg.max(-1, keepdims=True)
    return lg - np.log(np.exp(lg).sum(-1, keepdims=True)), tok


def verify(vocals16, lines, model_dir, lang=None, report=None):
    """Songs put lines on a regular grid. Score every lyric line in every slot on a short isolated clip,
    keep the best-fitting order, and time the words again inside each slot. Returns lines unchanged when
    the song has no regular grid."""
    lang = lang or guess_lang(" ".join(l["text"] for l in lines))
    st = np.array([l["start"] for l in lines]); d = np.diff(st)
    if len(d) < 4: return lines
    short = d[d < np.percentile(d, 50) * 1.3]; P = float(np.median(short[short > np.median(short) * .85]))
    ratio = d / P
    if np.mean(np.abs(ratio - np.round(ratio)) < .08) < .6: return lines
    texts = []
    for l in lines:
        if l["text"] not in texts: texts.append(l["text"])
    nslot = {t: max(1, int(round(np.median([min(l["end"] - l["start"], 4 * P) for l in lines if l["text"] == t]) / P))) for t in texts}
    med = np.median([len(clusters(t.replace(" ", ""))) for t in texts])
    for t in texts:                                    # letters are a steadier guide than a stretched ending
        if len(clusters(t.replace(" ", ""))) < med * 1.45: nslot[t] = 1
    n = len(vocals16) // STRIDE
    r = np.array([np.sqrt(np.mean(vocals16[i * STRIDE:(i + 1) * STRIDE] ** 2)) for i in range(n)])
    r = np.convolve(r, np.ones(15) / 15, "same"); on = r > np.percentile(r, 90) * .12
    blocks = []; s0 = None; gap = 0
    for i, o in enumerate(on):
        if o:
            if s0 is None: s0 = i
            e0 = i; gap = 0
        elif s0 is not None:
            gap += 1
            if gap > 50: blocks.append((s0 * .02, e0 * .02)); s0 = None
    if s0 is not None: blocks.append((s0 * .02, e0 * .02))
    blocks = [b for b in blocks if b[1] - b[0] > P * .6]
    slots = []
    for b in blocks:
        inside = st[(st > b[0] - .6) & (st < b[1])]
        if not len(inside): continue
        ph = np.median([(x - inside[0] + P / 2) % P - P / 2 for x in inside])
        k = 0
        while inside[0] + ph + k * P < b[1] - P * .4:
            slots.append((blocks.index(b), float(inside[0] + ph + k * P))); k += 1
    cache = {}
    sc = np.full((len(slots), len(texts)), np.nan)
    pre = .15
    for i, (_, a) in enumerate(slots):
        for ln in sorted(set(nslot.values())):
            x = vocals16[max(0, int((a - pre) * SR)):int((a + ln * P + .12) * SR)]
            if len(x) < SR // 2: continue
            cache[i, ln], tok = _lp_clip(x, model_dir, lang)
        for j, t in enumerate(texts):
            if (i, nslot[t]) not in cache: continue
            ids = [tok[c] for c in norm(t).lower() if c in tok and tok[c] > 3]
            lp = cache[i, nslot[t]]
            sc[i, j] = _viterbi(np.maximum(lp, -14), np.array(ids), 0, np.zeros(len(lp)))[1] / len(ids)
    rel = sc - np.nanmean(sc, 0)
    follows = {(lines[i]["text"], lines[i + 1]["text"]) for i in range(len(lines) - 1)}
    # what the plain alignment put near each slot gets a small bonus: the user's text is the default
    near = [min(lines, key=lambda l: abs(l["start"] - a))["text"] for _, a in slots]
    N = len(slots); V = np.full((N + 1, len(texts) + 1), -1e9); B = {}
    V[0, -1] = 0
    for i in range(N):
        for q in range(len(texts) + 1):
            if V[i, q] < -1e8: continue
            for j, t in enumerate(texts):
                k = nslot[t]
                if i + k > N or slots[i][0] != slots[i + k - 1][0] or np.isnan(sc[i, j]): continue
                g = V[i, q] + rel[i, j] * k + (.6 if near[i] == t else 0) + (.4 if q < len(texts) and (texts[q], t) in follows else 0)
                if g > V[i + k, j]: V[i + k, j] = g; B[i + k, j] = (i, q)
            if V[i, q] > V[i + 1, q]: V[i + 1, q] = V[i, q]; B[i + 1, q] = (i, q, 1)      # held note or ad-lib: no line here
    j = int(V[N].argmax()); i = N; seq = []
    if V[N, j] < -1e8: return lines
    while i > 0:
        b = B[i, j]
        if len(b) == 2: seq.append((b[0], texts[j]))
        i, j = b[0], b[1]
    seq.reverse()
    out = []
    for q, (i, t) in enumerate(seq):
        a = slots[i][1]; lp = cache[i, nslot[t]]; ws = t.split(); ids, own = [], []
        for w, word in enumerate(ws):
            for c in norm(word).lower():
                if c in tok and tok[c] > 3: ids.append(tok[c]); own.append(w)
        path = _viterbi(np.maximum(lp, -14), np.array(ids), 0, np.zeros(len(lp)))[0]
        off = max(0, a - pre) - .5; W = {}
        for f, s in enumerate(path):
            if s % 2: w = own[(s - 1) // 2]; W.setdefault(w, [f, f]); W[w][1] = f
        words = [dict(text=ws[w], start=round(off + f0 * .02, 3), end=round(off + f1 * .02 + .04, 3), score=round(float(rel[i, texts.index(t)]), 2)) for w, (f0, f1) in sorted(W.items())]
        limit = slots[seq[q + 1][0]][1] if q + 1 < len(seq) else 1e9
        for x, y in zip(words, words[1:] + [dict(start=limit)]):
            f = int(x["end"] / .02)
            while f < n and f * .02 < y["start"] - .02 and on[f]: f += 1
            x["end"] = round(max(x["end"], min(f * .02, y["start"])), 3)
        out.append(dict(text=t, start=words[0]["start"], end=words[-1]["end"], score=round(float(rel[i, texts.index(t)]), 2), words=words))
    # the same line is sung the same way each time: a word far from its usual place is pulled back
    for t in texts:
        same = [(l, slots[s][1]) for l, (s, _) in zip(out, seq) if l["text"] == t]
        if len(same) < 3 or len({len(l["words"]) for l, _ in same}) > 1: continue
        for w in range(len(same[0][0]["words"])):
            m = float(np.median([l["words"][w]["start"] - a for l, a in same]))
            for l, a in same:
                if abs(l["words"][w]["start"] - a - m) > .13:
                    l["words"][w]["start"] = round(a + m, 3)
                    if w: l["words"][w - 1]["end"] = min(l["words"][w - 1]["end"], round(a + m, 3)) if l["words"][w - 1]["end"] > a + m else round(a + m, 3)
                    l["words"][w]["end"] = max(l["words"][w]["end"], round(a + m + .1, 3))
        for l, a in same: l["start"] = l["words"][0]["start"]
    for x, y in zip(out, out[1:]):
        if x["end"] > y["start"]: x["end"] = y["start"]; x["words"][-1]["end"] = min(x["words"][-1]["end"], y["start"])
    if report is not None:
        report["line_period"] = round(P, 3)
        report["changed"] = [dict(at=round(l["start"], 1), sung=l["text"], file=near[s]) for l, (s, _) in zip(out, seq) if near[s] != l["text"]]
    return out
