"""Bangla spelling and wording check for lyrics, .srt, .lrc and plain text.

    python bangla_check.py FILE [--fix OUT] [--allow WORDS.txt] [--style] [--json OUT] [--poem]

Five layers, every finding with its line, word, reason and a suggestion:
  FIX    broken typing that is never right: hidden characters, signs in the wrong order,
         two vowel signs together, '|' for the daari, Assamese letters, old Bijoy font text.
         --fix OUT writes a copy with these repaired.
  CHECK  a word the Bangla dictionary does not know, with the closest real words.
         Never changed on its own: a song can use a village word, a name or a poetic form.
  STYLE  a word with an older spelling where the standard (promito) spelling differs,
         for example বাড়ী -> বাড়ি. --style also writes these into the --fix copy.
  SONG   not in the dictionary, but a real word with a sung ending (পায়েতে, আপনজনা) or two
         real words joined (নিত্যরাতে). Usually right in lyrics; the closest word is shown too.
  MIX    sadhu forms (করিয়া, তাহার) in a chalito text, or the other way round.
  INFO   small things: a word twice in a row, mixed digits, one nukta form in some words
         and another in others.

The dictionary (bn_BD Hunspell word list, about 88 000 stems with endings, and a list of the
50 000 most used Bangla words) is downloaded once into ~/.mash/bangla. Private word banks in
~/.mash/bangla/banks/*.txt are used too: bangla_dict.py makes one from a scanned dictionary you
own (for example the Bangla Academy Adhunik Bangla Abhidhan). Their headwords count as right and
come first among the suggestions.
Words in --allow (one per line), in ~/.mash/bangla/allow.txt and in bangla_allow.txt next to
the file are always accepted: put names and dialect words there.
"""
import argparse, glob, json, os, re, sys, unicodedata, urllib.request

HOME = os.path.expanduser("~/.mash/bangla")
SRC = {
    "bn_BD.dic": "https://raw.githubusercontent.com/LibreOffice/dictionaries/master/bn_BD/bn_BD.dic",
    "bn_BD.aff": "https://raw.githubusercontent.com/LibreOffice/dictionaries/master/bn_BD/bn_BD.aff",
    "bn_50k.txt": "https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/bn/bn_50k.txt",
}
WORD = re.compile(r"[\u0980-\u09E5\u09F0-\u09F6\u09F8-\u09FF\u200C\u200D]+")   # letters and signs, not digits or ৷
SIGN = "\u09BE\u09BF\u09C0\u09C1\u09C2\u09C3\u09C4\u09C7\u09C8\u09CB\u09CC\u09D7"   # vowel signs
MARK = SIGN + "\u0981\u0982\u0983\u09BC\u09CD"                                       # anything that must follow a letter
NUKTA = {"\u09DC": "\u09A1\u09BC", "\u09DD": "\u09A2\u09BC", "\u09DF": "\u09AF\u09BC"}  # ড় ঢ় য়, one code or two
SUFFIX = ("", "র", "এর", "তে", "কে", "টা", "টি", "টুকু", "গুলো", "গুলি", "দের", "রা", "ে", "য়", "ও", "ই", "েরা", "খানা", "ভাবে", "ওয়ালা")

# Older spellings and the standard one (Bangla Academy promito banan). Only clear cases:
# native and foreign words take ি / ু, so these lose the long sign.
STANDARD = {
    "বাড়ী": "বাড়ি", "গাড়ী": "গাড়ি", "শাড়ী": "শাড়ি", "ঘড়ী": "ঘড়ি", "পাখী": "পাখি", "হাতী": "হাতি",
    "খুশী": "খুশি", "বেশী": "বেশি", "তৈরী": "তৈরি", "সরকারী": "সরকারি", "দরকারী": "দরকারি",
    "বিদেশী": "বিদেশি", "দেশী": "দেশি", "ইংরেজী": "ইংরেজি", "আরবী": "আরবি", "হিন্দী": "হিন্দি",
    "রানী": "রানি", "কাহিনী": "কাহিনি", "শ্রেণী": "শ্রেণি", "শ্রেনী": "শ্রেণি", "শ্রেনি": "শ্রেণি",
    "দাবী": "দাবি", "চাবী": "চাবি", "কুমীর": "কুমির", "দীদি": "দিদি", "পূজো": "পুজো",
    "জানুয়ারী": "জানুয়ারি", "ফেব্রুয়ারী": "ফেব্রুয়ারি", "লাইব্রেরী": "লাইব্রেরি", "কোম্পানী": "কোম্পানি",
    "ডেলিভারী": "ডেলিভারি", "জার্মানী": "জার্মানি", "ভালবাসা": "ভালোবাসা", "ভালবাসি": "ভালোবাসি",
    "ভালবাসে": "ভালোবাসে", "ভালবেসে": "ভালোবেসে", "পূবালী": "পুবালি",
}
STEM_ANY = {"ভালবাস": "ভালোবাস", "ভালবেস": "ভালোবেস"}            # every ending
STANDARD = {unicodedata.normalize("NFC", k): unicodedata.normalize("NFC", v) for k, v in STANDARD.items()}
LEFT = "\u09BF\u09C7\u09C8"                                         # ি ে ৈ are drawn left of their letter
CONS = "\u0995-\u09B9\u09CE\u09DC\u09DD\u09DF"
SADHU = re.compile(r"(?:িয়াছে|িয়াছি|িয়াছিল|িয়াছেন|িতেছে|িতেছি|িতেছিল|িতেছেন|ইয়াছে|ইতেছে)$")
SADHU_WORDS = {"তাহার", "তাহারা", "তাহাদের", "তাহাকে", "তাহা", "ইহা", "ইহার", "উহা", "উহার", "যাহা", "যাহার", "কাহার",
               "তাঁহার", "তাঁহারা", "যাহাতে", "সেই সকল", "এবং", "হইয়া", "হইল", "হইবে", "হইতে", "করিয়া", "যাইয়া", "আসিয়া", "দিয়া",
               "লইয়া", "গিয়াছে", "করিল", "করিবে", "বলিল", "কহিল", "দেখিল"}
SADHU_WORDS.discard("এবং"); SADHU_WORDS.discard("সেই সকল")
CHALITO_WORDS = {"করে", "করছে", "করেছে", "করল", "করবে", "তার", "তারা", "এটা", "ওটা", "যা", "হয়ে", "হল", "হলো", "হবে", "দিয়ে", "নিয়ে", "গিয়ে", "এসে", "বলল", "দেখল", "যাচ্ছে", "আসছে"}
CHALITO = re.compile(r"(?:েছে|েছি|েছিল|েছেন|চ্ছে|চ্ছি|চ্ছিল|ছিলাম|লাম)$")
CHALITO_ONLY = {"করছে", "করেছে", "করল", "এটা", "ওটা", "হয়ে", "হলো", "নিয়ে", "গিয়ে", "এসে", "বলল", "দেখল", "যাচ্ছে", "আসছে"}
# a few verbs end like sadhu forms and are chalito words too
SADHU_LOOKALIKE = {"দিল", "নিল", "ছিল", "এল", "গেল", "হল", "পেল", "খেল", "দিত", "নিত", "ছিলাম", "দিলাম", "নিলাম", "খেলাম", "পেলাম", "গেলাম", "এলাম", "হলাম", "দিবে", "নিবে", "গিয়া"}
BIJOY = re.compile(r"[ÒÓ‡ˆ¨¯©ÿ†Ö¶®ÔÕÑ]")  # characters the old Bijoy font maps to Bangla letters


def say(*a): print(*a, flush=True)


def fetch(quiet=False):
    """Download the word lists once. Returns the folder, or None when offline."""
    os.makedirs(HOME, exist_ok=True)
    for f, u in SRC.items():
        p = os.path.join(HOME, f)
        if os.path.exists(p) and os.path.getsize(p) > 1000: continue
        try:
            if not quiet: say("downloading", f, "(once)")
            urllib.request.urlretrieve(u, p + ".part"); os.replace(p + ".part", p)
        except Exception as e:
            if not quiet: say("  could not download", f, "-", e)
    aff = os.path.join(HOME, "bn_BD.aff"); fixed = os.path.join(HOME, "bn_fixed.aff")
    if os.path.exists(aff) and not os.path.exists(fixed):   # the published .aff has '2$' in four places
        t = open(aff, encoding="utf8").read(); t = re.sub(r"^((?:SFX|PFX)\s+\S+\s+[YN]\s+\d+)\$", r"\1", t, flags=re.M)
        open(fixed, "w", encoding="utf8").write(t)
        import shutil; shutil.copy(os.path.join(HOME, "bn_BD.dic"), os.path.join(HOME, "bn_fixed.dic"))
    return HOME if os.path.exists(fixed) else None


class Words:
    """Every word source behind one is_known() and one suggest()."""

    def __init__(self, allow=(), quiet=False, banks=True):
        self.engines = []; self.allow = {nfc(w) for w in allow if w.strip()}; self.freq = {}; self.hun = None; self.sym = None
        d = fetch(quiet)
        if d:
            try:
                from spylls.hunspell import Dictionary
                self.hun = Dictionary.from_files(os.path.join(d, "bn_fixed")); self.engines.append("Hunspell bn_BD")
            except ImportError:
                if not quiet: say("  pip install spylls  (for the full dictionary with endings)")
            f = os.path.join(d, "bn_50k.txt")
            if os.path.exists(f):
                for line in open(f, encoding="utf8"):
                    p = line.split()
                    if len(p) == 2 and WORD.fullmatch(p[0]): self.freq[nfc(p[0])] = int(p[1])
                self.engines.append("50 000 most used words")
        self.bank, self.scan = {}, set()
        for f in sorted(glob.glob(os.path.join(HOME, "banks", "*.txt"))) if banks else []:
            n0 = len(self.bank)
            for line in open(f, encoding="utf8"):
                if line.startswith("#"): continue
                p = line.rstrip("\n").split("\t")
                if not p[0]: continue
                w = nfc(p[0]); head = len(p) > 1 and p[1] == "H"; seen = int(p[2]) if len(p) > 2 and p[2].isdigit() else 1
                sure = len(p) < 4 or p[3] != "B"            # B: read from a scan, not confirmed by another dictionary
                if " " in w: continue
                if not sure: self.scan.add(w); continue       # misreads look like real typos (আকশ্মিক): never accept them
                self.bank[w] = self.bank.get(w) or ("H" if head else "W")
                # confirmed words lead the suggestions; unconfirmed ones only count as known, and suggest only when seen on 2 pages
                self.freq[w] = max(self.freq.get(w, 0), (400 if head else 20) + 10 * seen)
            if len(self.bank) > n0: self.engines.append(f"word bank {os.path.basename(f)[:-4]} ({len(self.bank) - n0} confirmed words)")
        self.shapes = {}                                  # dictionary headword spelling for every shape
        rank = lambda w: (self.bank.get(w) == "H", self.freq.get(w, 0))
        for w in self.bank:
            sh = shape(w); o = self.shapes.get(sh)
            if o is None or rank(w) > rank(o): self.shapes[sh] = w
        try:
            from symspellpy import SymSpell
            self.sym = SymSpell(max_dictionary_edit_distance=2, prefix_length=7)
            for w, n in self.freq.items():
                if n >= 3: self.sym.create_dictionary_entry(w, n)
        except ImportError:
            pass
        self._cache = {}

    def is_known(self, w):
        if w in self._cache: return self._cache[w]
        ok = None
        for v in variants(w):
            if v in self.allow: ok = "allow"; break
            if v in self.bank: ok = "dictionary"; break
            if self.hun is not None and self.hun.lookup(v): ok = "dictionary"; break
        if ok is None and self.freq.get(w, 0) >= 25: ok = "common"     # used often, missing from the dictionary
        self._cache[w] = ok; return ok

    def song_form(self, w):
        """A real word with a sung or poetic ending (পায়েতে, আপনজনা), or two real words joined (নিত্যরাতে)."""
        for end in ("তে", "রে", "গো", "লো", "রি", "খানি", "খানা", "টি", "া", "ে", "ই", "ও"):
            st = w[: -len(end)]
            if w.endswith(end) and len(st) >= 2 and st[-1] != "\u09CD" and self.is_known(st) not in (None, "common"): return f"sung form of {st} + {end}"
        best = None
        for i in range(2, len(w) - 1):
            a, b = w[:i], w[i:]
            if b[0] in MARK or a[-1] == "\u09CD" or len(a) < 2 or len(b) < 2: continue
            if self.is_known(a) == "dictionary" and self.is_known(b) == "dictionary" and (best is None or min(len(a), len(b)) > min(map(len, best))): best = (a, b)
        return f"two words joined: {best[0]} + {best[1]}" if best else None

    def dict_spelling(self, w, known=False):
        """The dictionary's own spelling when w sounds the same but is written another way, else None.
        known: w is accepted elsewhere, so only a far more used dictionary spelling of a long word counts."""
        if not self.shapes or any(v in self.bank for v in variants(w)): return None
        for end in ("", "ের", "র", "ে", "য়", "তে", "কে", "টি", "টা", "গুলো", "দের", "ই", "ও", "রা", "েরা"):
            if end and not w.endswith(end): continue
            st = w[: len(w) - len(end)] if end else w
            if end and st in self.bank: return None             # a dictionary word with an ending: fine
            g = self.shapes.get(shape(st))
            if not g or g == st or len(re.sub(f"[{MARK}]", "", st)) < 3: continue
            if known and (len(re.sub(f"[{MARK}]", "", st)) < 4 or self.freq.get(g, 0) < 20 * max(1, self.freq.get(w, 0), self.freq.get(st, 0)) or self.bank.get(g) != "H"): continue
            return g + end
        return None

    def suggest(self, w, n=3, slow=True):
        out = []
        if self.sym is not None:
            from symspellpy import Verbosity
            for s in self.sym.lookup(w, Verbosity.ALL, max_edit_distance=2)[:12]: out.append(s.term)
        if self.hun is not None and slow and not any(s != w and shape(s) == shape(w) for s in out) and not self.dict_spelling(w):        # Hunspell's own guesses are good but slow: 3 seconds at most
            import time; t = time.time()
            try:
                for i, s in enumerate(self.hun.suggest(w)):
                    out.append(nfc(s))
                    if i > 4 or time.time() - t > 3: break
            except Exception: pass
        seen, res = set(), []
        for s in out:
            if s != w and s not in seen and all(self.is_known(x) for x in s.split()): seen.add(s); res.append(s)
        d = self.dict_spelling(w)
        if d and d not in res and all(self.is_known(x) for x in d.split()): res.append(d)
        res.sort(key=lambda s: (s != d, shape(s) != shape(w), dist(s, w), -self.freq.get(s, 0)))   # the dictionary spelling first, then same sound
        return res[:n]


SAME = str.maketrans({"ী": "ি", "ূ": "ু", "ঈ": "ই", "ঊ": "উ", "ণ": "ন", "ষ": "স", "শ": "স", "য": "জ", "ৎ": "ত", "ঙ": "ং", "ঢ": "ড", "ৈ": "ে", "ৌ": "ো"})


def shape(w):
    """How a word sounds when the letters people mix up are made one: উজ্জল and উজ্জ্বল get the same shape."""
    w = unicodedata.normalize("NFC", w).replace("\u200C", "").replace("\u200D", "").replace("\u0981", "")
    w = re.sub("\u09CD[\u09AC\u09AF\u09B0]", "", w).replace("\u09CD", "").replace("\u09BC", "")   # ্ব ্য ্র joins, hasanta, nukta
    return w.translate(SAME)


def nfc(s): return unicodedata.normalize("NFC", s.strip())


def variants(w):
    """The same word in the forms different keyboards produce."""
    a = nfc(w); b = a
    for one, two in NUKTA.items(): b = b.replace(two, one)
    c = a.replace("\u200C", "").replace("\u200D", "")
    return list(dict.fromkeys([a, b, c, w]))


def dist(a, b):
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        q = [i]
        for j, y in enumerate(b, 1): q.append(min(p[j] + 1, q[j - 1] + 1, p[j - 1] + (x != y)))
        p = q
    return p[-1]


def read_lines(path):
    """[(line number, text)] for .srt, .vtt, .lrc and plain text: times and numbers left out."""
    out = []
    for i, t in enumerate(open(path, encoding="utf-8-sig", errors="replace").read().splitlines(), 1):
        s = t.strip()
        if not s or s.isdigit() or "-->" in s or s.upper() == "WEBVTT": continue
        s = re.sub(r"\[\d+:\d+(?:[.:]\d+)?\]|<\d+:\d+(?:[.:]\d+)?>", "", s)   # lrc times, also word times
        s = re.sub(r"^\[(?:ar|ti|al|by|offset|length|re|ve):.*\]$", "", s)
        s = re.sub(r"</?[a-z][^>]*>", "", s)                             # <i>, <font>
        if s.strip(): out.append((i, s.strip()))
    return out


def unicode_issues(text):
    """Typing problems inside one line: [(kind, found, fixed, why)]."""
    out = []; add = lambda k, a, b, why: out.append((k, a, b, why))
    for ch, name in (("\u200B", "zero width space"), ("\uFEFF", "hidden BOM"), ("\u00AD", "soft hyphen"), ("\u2060", "word joiner")):
        if ch in text: add("FIX", name, "", "hidden character, take it out")
    if re.search(r"\u09A4\u09CD\u200D", text): add("FIX", "ত্‍", "ৎ", "khanda ta typed as ta + hasanta + joiner")
    if "\u0985\u09BE" in text: add("FIX", "অা", "আ", "a + aa-kar looks like আ but is two letters")
    for m in re.finditer(r"\u09BE\u09C7|\u09D7\u09C7", text): add("FIX", m.group(), "ো" if m.group()[0] == "\u09BE" else "ৌ", "the two parts of o-kar are in the wrong order")
    for m in re.finditer(r"\u09C7\u09BE", text): add("FIX", m.group(), "ো", "e-kar + aa-kar typed apart, write ো")
    for m in re.finditer(r"\u09C7\u09D7", text): add("FIX", m.group(), "ৌ", "e-kar + au mark typed apart, write ৌ")
    for m in re.finditer(f"[{SIGN}][{SIGN}]", text):
        if m.group() not in ("\u09C7\u09BE", "\u09C7\u09D7", "\u09BE\u09C7", "\u09D7\u09C7"): add("FIX", m.group(), m.group()[0], "two vowel signs together")
    for m in re.finditer(f"\u09CD[{SIGN}]", text): add("FIX", m.group(), m.group()[1], "vowel sign after hasanta")
    for m in re.finditer(f"(?:^|(?<=[\\s,।!?\"'(\u200C\u200D]))[\u200C\u200D]*([{LEFT}])([{CONS}](?:\u09CD[{CONS}])*\u09BC?)", text): add("FIX", m.group().strip("\u200C\u200D"), m.group(2) + m.group(1), "the sign was typed before its letter, the old typewriter way")
    for m in re.finditer(f"(?:^|(?<=[\\s,।!?\"'(\u200C\u200D]))[{MARK}](?![{CONS}])", text):
        if m.group() not in LEFT: add("FIX", m.group(), "", "a sign at the start of a word has no letter to sit on")
    if "\u09F7" in text: add("FIX", "৷", "।", "a number sign that looks like the daari")
    if re.search(r"[\u0980-\u09E5][০-৯0-9]|[০-৯0-9][\u0980-\u09E5]", text): add("INFO", "number stuck to a word", "", "put a space between the word and the number")
    for m in re.finditer(r"(?!\u0985\u09BE)[\u0985-\u0994][\u09BE-\u09CC]", text): add("FIX", m.group(), m.group()[0], "vowel sign after a full vowel letter")
    for m in re.finditer(r"([\u0981\u0982])\1", text): add("FIX", m.group(), m.group()[0], "the same mark twice")
    for a, b in (("\u09F0", "র"), ("\u09F1", "ব")):
        if a in text: add("FIX", a, b, "Assamese letter in Bangla text")
    if "|" in text and WORD.search(text): add("FIX", "|", "।", "straight bar typed for the daari")
    if re.search(r"[\u0980-\u09FF][a-zA-Z]|[a-zA-Z][\u0980-\u09FF]", text): add("FIX", "Latin letter inside a Bangla word", "", "an English letter is stuck to Bangla letters")
    if len(BIJOY.findall(text)) >= 2 and not WORD.search(text): add("FIX", "old Bijoy font text", "", "convert it to Unicode first (Avro or Bijoy converter)")
    if re.search(r"\s[।,?!]", text): add("INFO", "space before ।", "", "no space before ।  ,  ?  !")
    if re.search(r"[।,?!][\u0980-\u09FF]", text): add("INFO", "no space after ।", "", "put a space after ।  ,  ?  !")
    if "  " in text: add("INFO", "double space", " ", "one space is enough")
    return out


def repair(text, style=False):
    t = text
    for ch in ("\u200B", "\uFEFF", "\u00AD", "\u2060"): t = t.replace(ch, "")
    t = re.sub(r"\u09A4\u09CD\u200D", "\u09CE", t).replace("\u0985\u09BE", "\u0986").replace("\u09F7", "।")
    t = re.sub(f"(?:^|(?<=[\\s,।!?\"'(]))[\u200C\u200D]*([{LEFT}])([{CONS}](?:\u09CD[{CONS}])*\u09BC?)", r"\2\1", t)
    t = t.replace("\u09BE\u09C7", "\u09CB").replace("\u09D7\u09C7", "\u09CC").replace("\u09C7\u09BE", "\u09CB").replace("\u09C7\u09D7", "\u09CC")
    t = re.sub(f"([{SIGN}])[{SIGN}]+", r"\1", t); t = re.sub(f"\u09CD([{SIGN}])", r"\1", t)
    t = re.sub(r"([\u0985-\u0994])[\u09BE-\u09CC]", r"\1", t); t = re.sub(r"([\u0981\u0982])\1+", r"\1", t)
    t = t.replace("\u09F0", "র").replace("\u09F1", "ব")
    if WORD.search(t): t = t.replace("|", "।")
    t = re.sub(r"\s+([।,?!])", r"\1", t); t = re.sub(r"  +", " ", t)
    t = unicodedata.normalize("NFC", t)
    if style:
        for w in set(WORD.findall(t)):
            s = standard(w)
            if s: t = re.sub(rf"(?<![\u0980-\u09FF]){re.escape(w)}(?![\u0980-\u09FF])", s, t)
    return t


def standard(w):
    """The standard spelling when w is an older form, else None."""
    w = nfc(w)
    for v in variants(w):
        for stem, good in STEM_ANY.items():
            if v.startswith(stem): return good + v[len(stem):]
        for stem, good in STANDARD.items():
            rest = v[len(stem):]
            if v.startswith(stem) and rest in SUFFIX and not (rest and rest[0] in SIGN and good[-1] in SIGN): return good + rest
    return None


def check_lines(lines, words, allow_mix=False):
    found = []; add = lambda ln, lvl, what, fix, why: found.append(dict(line=ln, level=lvl, word=what, fix=fix, why=why))
    sadhu, chalito, nukta, seen_bad, twice = [], [], {"one": 0, "two": 0}, {}, {}
    for ln, text in lines:
        for k, a, b, why in unicode_issues(text): add(ln, k, a, b, why)
        if re.search("[০-৯]", text) and re.search("[0-9]", text): add(ln, "INFO", "digits", "", "Bangla and English digits in one line")
        toks = WORD.findall(repair(text))
        for a, b in zip(toks, toks[1:]):
            if a == b and len(a) > 1: twice.setdefault(a, []).append(ln)
        for w in toks:
            for one, two in NUKTA.items():
                if one in w: nukta["one"] += 1
                if two in w: nukta["two"] += 1
            w = w.strip("\u200C\u200D")
            if len(w) < 2 or re.search(r"\u09CD$", w) and len(w) < 3: continue
            if w in SADHU_WORDS or SADHU.search(w): sadhu.append((ln, w))
            elif w in CHALITO_ONLY or CHALITO.search(w): chalito.append((ln, w))
            s = standard(w)
            if s and s != w: add(ln, "STYLE", w, s, "older spelling; the standard (promito) spelling is " + s); continue
            known = words.is_known(w)
            if known in ("dictionary", "common"):
                d = words.dict_spelling(w, known=True)
                if d and d != w: add(ln, "STYLE", w, d, "the Bangla dictionary spells it " + d); continue
            if w.endswith("\u09CD") and not words.is_known(w): add(ln, "CHECK", w, "", "word ends with hasanta, check it"); continue
            if not known:
                if w in seen_bad: add(ln, *seen_bad[w]); continue
                sf = words.song_form(w); sg = words.suggest(w, slow=not sf)
                if sf and sf.startswith("two words") and sg and dist(sg[0], w) == 1 and words.bank.get(sg[0]) == "H": sf = None   # one letter from a dictionary headword: a typo
                if sf: seen_bad[w] = ("SONG", w, "", sf + (" (if a typo, closest: " + ", ".join(sg) + ")" if sg else ""))
                else:
                    note = "; seen in a dictionary scan but not confirmed" if any(v in words.scan for v in variants(w)) else ""
                    seen_bad[w] = ("CHECK", w, sg[0] if sg else "", (("not in the dictionary" + note + "; closest: " + ", ".join(sg)) if sg else "not in the dictionary" + note + ", no close word: a name or a village word? add it to bangla_allow.txt"))
                add(ln, *seen_bad[w])
    for w, at in twice.items(): add(at[0], "INFO", f"{w} {w}", "", f"the same word twice in a row, {len(at)} times: fine in a song, a slip in prose")
    if nukta["one"] and nukta["two"]: add(0, "INFO", "ড় ঢ় য়", "", f"written two ways in this text ({nukta['one']} as one code, {nukta['two']} as two). It looks the same, but search and some fonts treat them apart: --fix makes them one way")
    if sadhu and chalito and not allow_mix:
        lead, other = (sadhu, chalito) if len(sadhu) < len(chalito) else (chalito, sadhu)
        kind = "sadhu" if lead is sadhu else "chalito"
        for ln, w in lead[:12]: add(ln, "MIX", w, "", f"{kind} form in a text that is mostly {'chalito' if kind == 'sadhu' else 'sadhu'} (e.g. {other[0][1]}); fine in old songs and poems if meant")
    order = {"FIX": 0, "STYLE": 1, "CHECK": 2, "MIX": 3, "SONG": 4, "INFO": 5}
    found.sort(key=lambda f: (order[f["level"]], f["line"])); return found


def one_nukta(text):
    """Make ড় ঢ় য় one form (the two-code form, which NFC keeps)."""
    for one, two in NUKTA.items(): text = text.replace(one, two)
    return text


def check_file(path, allow_file=None, quiet=False, allow_mix=False):
    allow = []
    for f in (allow_file, os.path.join(HOME, "allow.txt"), os.path.join(os.path.dirname(os.path.abspath(path)), "bangla_allow.txt")):
        if f and os.path.exists(f): allow += [l.strip() for l in open(f, encoding="utf8") if l.strip() and not l.startswith("#")]
    W = Words(allow, quiet)
    return check_lines(read_lines(path), W, allow_mix), W.engines


def report(found, engines, path):
    n = {k: sum(f["level"] == k for f in found) for k in ("FIX", "STYLE", "CHECK", "MIX", "SONG", "INFO")}
    out = [f"বানান চেক / Bangla check: {os.path.basename(path)}", "engines: " + (", ".join(engines) or "typing rules only (no dictionary: run once with internet)"),
           "  ".join(f"{k} {v}" for k, v in n.items())]
    for f in found:
        where = f"line {f['line']:>3}" if f["line"] else "whole   "
        out.append(f"{f['level']:<5} {where}  {f['word']}" + (f"  ->  {f['fix']}" if f["fix"] else "") + f"   ({f['why']})")
    if not found: out.append("no problems found")
    return "\n".join(out)


def fix_file(src, dst, style=False):
    raw = open(src, encoding="utf-8-sig", errors="replace").read()
    out = [repair(l, style) if WORD.search(l) or "|" in l else l for l in raw.splitlines()]
    t = one_nukta("\n".join(out)) + ("\n" if raw.endswith("\n") else "")
    open(dst, "w", encoding="utf8").write(t); return dst


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", nargs="?"); p.add_argument("--fix", metavar="OUT", help="write a repaired copy (FIX lines, and STYLE with --style)")
    p.add_argument("--style", action="store_true", help="with --fix: also use the standard spellings"); p.add_argument("--allow", help="file of words that are always right")
    p.add_argument("--json", metavar="OUT", help="also save the findings as JSON"); p.add_argument("--poem", action="store_true", help="do not report sadhu and chalito mixed")
    p.add_argument("--fetch", action="store_true", help="only download the word lists")
    a = p.parse_args(argv)
    if a.fetch or not a.file: return say("ready:" if fetch() else "offline:", HOME)
    found, eng = check_file(a.file, a.allow, allow_mix=a.poem); say(report(found, eng, a.file))
    if a.json: json.dump(dict(file=a.file, engines=eng, found=found), open(a.json, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    if a.fix: say("repaired copy:", fix_file(a.file, a.fix, a.style))
    return 1 if any(f["level"] == "FIX" for f in found) else 0


if __name__ == "__main__": sys.exit(main())
