"""Turn a scanned Bangla dictionary (PDF) into a private word bank for bangla_check.py.

    python bangla_dict.py build DICTIONARY.pdf [--name adhunik] [--from N --to M] [--jobs 2]
    python bangla_dict.py words OCR_FOLDER --name adhunik       (only rebuild the list from read pages)
    python bangla_dict.py install WORDS.txt [--name adhunik]   (a ready list, e.g. from another computer)
    python bangla_dict.py pull [REPO_URL]                     (copy the banks from your own private GitHub repo)
    python bangla_dict.py list

How it reads: every page is drawn at 300 dpi, split into its two columns, and read twice with
Tesseract Bangla (the best model and the standard model). A word is kept only when both readings
agree on that page. Headwords (the word before /pronunciation/) are marked H. The pronunciation
between / / and the word history between [ ] are left out: they are not spellings.
Pages already read are kept in OCR_FOLDER, so a stopped build goes on where it stopped.

The bank is saved in ~/.mash/bangla/banks/NAME.txt and every MASH Bangla tool uses it from then on.
It stays on this computer: a word list taken from a published dictionary belongs to its publisher,
so never put it in a public repo.

Needs: tesseract with the Bangla model (ben.traineddata, best and standard), poppler (pdftoppm), numpy, pillow.
"""
import argparse, glob, os, re, shutil, subprocess, sys, unicodedata
from concurrent.futures import ThreadPoolExecutor

REPO = os.environ.get("MASH_WORD_BANK_REPO", "https://github.com/kdbn121/mash-bangla-word-bank")   # private: only its owner can read it
HOME = os.path.expanduser("~/.mash/bangla"); BANKS = os.path.join(HOME, "banks"); TESS = os.path.join(HOME, "tessdata")
MODELS = {"best": "https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/main/ben.traineddata",
          "std": "https://raw.githubusercontent.com/tesseract-ocr/tessdata/main/ben.traineddata"}
BN = "\u0980-\u09E5\u09F0-\u09FF\u200C\u200D"
TOKEN = re.compile(f"[{BN}]+")
HEAD = re.compile(f"^\\s*([{BN}][{BN} \\-]*?)\\s*[০-৯1-9]?\\s*/[^/\\n]{{1,60}}/")


def say(*a): print(*a, flush=True)


def models():
    for m, u in MODELS.items():
        d = os.path.join(TESS, m); f = os.path.join(d, "ben.traineddata")
        if os.path.exists(f) and os.path.getsize(f) > 100000: continue
        os.makedirs(d, exist_ok=True); say("downloading the Bangla reading model", m)
        import urllib.request; urllib.request.urlretrieve(u, f + ".part"); os.replace(f + ".part", f)
    return TESS


def read_page(pdf, n, out, tess):
    import numpy as np
    from PIL import Image
    base = os.path.join(out, f"p{n:04d}")
    if os.path.exists(base + ".best.txt") and os.path.exists(base + ".std.txt"): return n
    tmp = os.path.join(out, f".tmp{n}")
    subprocess.run(["pdftoppm", "-f", str(n), "-l", str(n), "-r", "300", "-gray", "-singlefile", pdf, tmp], check=True)
    im = np.array(Image.open(tmp + ".pgm")); h, w = im.shape
    d = (im < 128).sum(0); m = d[w // 3: 2 * w // 3]; g = w // 3 + int(np.argmin(np.convolve(m, np.ones(15), "same")))  # the gap between columns
    parts = []
    for i, c in enumerate((im[:, :g], im[:, g:])):
        p = f"{tmp}_{i}.png"; Image.fromarray(c).save(p); parts.append(p)
    for model in ("best", "std"):
        txt = [subprocess.run(["tesseract", p, "stdout", "--tessdata-dir", os.path.join(tess, model), "-l", "ben", "--psm", "6"], capture_output=True, text=True).stdout for p in parts]
        open(f"{base}.{model}.txt.part", "w", encoding="utf8").write("\n=====COLUMN=====\n".join(txt)); os.replace(f"{base}.{model}.txt.part", f"{base}.{model}.txt")
    for f in [tmp + ".pgm"] + parts: os.remove(f)
    return n


def clean(t):
    t = unicodedata.normalize("NFC", t)
    t = re.sub(r"/[^/\n]{1,60}/", " ", t)        # pronunciation
    t = re.sub(r"\[[^\]\n]{0,80}\]", " ", t)       # word history
    return t


def page_words(text):
    """(words, headwords) of one page reading."""
    heads = set()
    for line in unicodedata.normalize("NFC", text).splitlines():
        m = HEAD.match(line)
        if m:
            h = m.group(1).strip(" -")
            if 2 <= len(h) <= 40: heads.add(h)
    words = {w.strip("\u200C\u200D") for w in TOKEN.findall(clean(text))}
    return {w for w in words if len(w) >= 2 and not w.endswith("\u09CD") or len(w) >= 3}, heads


def ok_shape(w):
    """Throw away readings no Bangla word can have."""
    if re.search(r"[\u09BE-\u09CC\u09D7][\u09BE-\u09CC\u09D7]|^[\u0981-\u0983\u09BC-\u09CD]|\u09CD\u09CD|(.)\1\1", w): return False
    if re.search(r"[\u0985-\u0994][\u09BE-\u09CC]", w): return False
    return True


def words_from(ocr):
    count, head = {}, set()
    pages = sorted(glob.glob(os.path.join(ocr, "p*.best.txt")))
    for f in pages:
        s = f.replace(".best.txt", ".std.txt")
        if not os.path.exists(s): continue
        wb, hb = page_words(open(f, encoding="utf8").read()); ws, hs = page_words(open(s, encoding="utf8").read())
        for w in wb & ws:
            if ok_shape(w): count[w] = count.get(w, 0) + 1
        for h in hb & hs:
            if all(ok_shape(x) for x in h.split()): head.add(h)
    return count, head, len(pages)


# letters the reading models mix up in the same way, so two models can agree on a wrong word
SWAPS = [("ং", "ৎ"), ("ৎ", "ং"), ("ন্ত", "ত্ত"), ("ত্ত", "ন্ত"), ("ন্ব", "ত্ব"), ("দশী", "দর্শী"), ("দশন", "দর্শন"), ("দশ", "দর্শ"), ("ধ্ব", "ঞ্ব"),
         ("ক্ক", "ক্র"), ("ন্ঞ", "জ্ঞ"), ("থ", "খ"), ("খ", "থ"), ("ম", "স"), ("ব", "র"), ("ত্ব", "ত্ত্ব"), ("্‌", "্"), ("ড়", "ড়"), ("য়", "য়"),
         ("দধ", "দ্ধ"), ("ধব", "ধ্ব"), ("ত্ম", "ত্ন"), ("শ্ম", "স্ম"), ("স্ত", "ন্ত"), ("ন্ত", "স্ত"), ("ষ্ট", "ষ্ঠ"), ("ষ্ঠ", "ষ্ট"),
         ("ঞ্জ", "ঞ্চ"), ("ণ্ড", "ন্ড"), ("ক্ষ", "ক্স"), ("ৃ", "ু"), ("ু", "ৃ"), ("ী", "ি"), ("ি", "ী"), ("ূ", "ু"), ("ব্", "ব্র"), ("দ্র", "দ্রু")]


def vet(rows, count):
    """Mark each word A (another dictionary or the 50 000 list knows it) or B (only this scan).
    A B word one known swap away from an A word is a reading mistake: it is replaced."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bangla_check as C
        W = C.Words(quiet=True, banks=False)
    except Exception as e:
        say("no second dictionary to confirm words (", e, "): every word is kept as B"); return {w: (k, "B") for w, k in rows.items()}, 0
    known = lambda w: (W.hun is not None and any(W.hun.lookup(v) for v in C.variants(w))) or W.freq.get(w, 0) >= 3
    out, fixed = {}, 0
    for w, kind in rows.items():
        if known(w): out[w] = (out.get(w, (kind,))[0] if out.get(w, ("W",))[0] == "H" else kind, "A"); continue
        good = None
        for a, b in SWAPS:
            i = w.find(a)
            while i >= 0 and not good:
                v = unicodedata.normalize("NFC", w[:i] + b + w[i + len(a):])
                if v != w and known(v): good = v
                i = w.find(a, i + 1)
            if good: break
        if good:
            fixed += 1; count[good] = count.get(good, 0) + count.get(w, 0)
            out[good] = ("H" if kind == "H" or out.get(good, ("W",))[0] == "H" else "W", "A")
        else: out.setdefault(w, (kind, "B"))
    return out, fixed


def save_bank(count, head, name):
    os.makedirs(BANKS, exist_ok=True); f = os.path.join(BANKS, name + ".txt")
    rows = {}
    for h in head:
        rows[h] = "H"
        for x in h.split():
            if len(x) >= 2: rows.setdefault(x, "W")
    for w in count: rows.setdefault(w, "W")
    rows, fixed = vet(rows, count)
    with open(f, "w", encoding="utf8") as o:
        o.write(f"# MASH Bangla word bank '{name}'. Private: from a dictionary you own. Columns: word, H headword or W word, pages seen, A confirmed by a second dictionary or B only in this scan.\n")
        for w in sorted(rows): o.write(f"{w}\t{rows[w][0]}\t{count.get(w, 0)}\t{rows[w][1]}\n")
    say(f"confirmed by a second dictionary: {sum(v[1] == 'A' for v in rows.values())}; reading mistakes repaired: {fixed}; only in this scan: {sum(v[1] == 'B' for v in rows.values())}")
    return f, len(rows), sum(v[0] == "H" for v in rows.values())


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["build", "words", "install", "list", "pull"]); p.add_argument("src", nargs="?")
    p.add_argument("--name", default="adhunik"); p.add_argument("--from", dest="first", type=int, default=1); p.add_argument("--to", type=int)
    p.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1)); p.add_argument("--ocr", help="folder for the page readings")
    a = p.parse_args(argv)
    if a.cmd == "list":
        for f in sorted(glob.glob(os.path.join(BANKS, "*.txt"))): say(os.path.basename(f), sum(1 for l in open(f, encoding="utf8") if not l.startswith("#")), "words")
        return
    if a.cmd == "pull":
        if not shutil.which("git"): sys.exit("Install git first (Windows: winget install Git.Git), then sign in to GitHub")
        url = a.src or REPO; d = os.path.join(HOME, "wordbank-repo")
        r = subprocess.run(["git", "-C", d, "pull", "-q"] if os.path.isdir(os.path.join(d, ".git")) else ["git", "clone", "-q", "--depth", "1", url, d])
        if r.returncode: sys.exit("Could not read " + url + ". It is private: sign in to GitHub on this computer with the account that owns it")
        os.makedirs(BANKS, exist_ok=True); n = 0
        for f in glob.glob(os.path.join(d, "banks", "*.txt")): shutil.copy(f, BANKS); n += 1; say("installed:", os.path.basename(f))
        return say(f"{n} word bank(s) in {BANKS}")
    if a.cmd == "install":
        os.makedirs(BANKS, exist_ok=True); d = os.path.join(BANKS, a.name + ".txt"); shutil.copy(a.src, d); return say("installed:", d)
    if a.cmd == "words":
        c, h, n = words_from(a.src); f, k, nh = save_bank(c, h, a.name); return say(f"{n} pages, {k} words ({nh} headwords) -> {f}")
    if not shutil.which("tesseract") or not shutil.which("pdftoppm"): sys.exit("Install tesseract and poppler first (Windows: winget install UB-Mannheim.TesseractOCR and oschwartz10612.Poppler)")
    tess = models(); ocr = a.ocr or os.path.join(HOME, "ocr_" + a.name); os.makedirs(ocr, exist_ok=True)
    total = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", a.src], capture_output=True, text=True).stdout).group(1))
    pages = range(a.first, min(a.to or total, total) + 1); say(f"{len(pages)} pages, {a.jobs} at a time; about {len(pages) * 7 // a.jobs // 60} minutes")
    done = 0
    with ThreadPoolExecutor(a.jobs) as ex:
        for _ in ex.map(lambda n: read_page(a.src, n, ocr, tess), pages):
            done += 1
            if done % 25 == 0: say(f"  {done}/{len(pages)} pages read")
    c, h, n = words_from(ocr); f, k, nh = save_bank(c, h, a.name); say(f"{n} pages, {k} words ({nh} headwords) -> {f}")


if __name__ == "__main__": main()
