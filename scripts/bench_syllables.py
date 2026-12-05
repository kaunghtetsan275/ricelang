"""Compare ricelang's syllable split with other tools on the thai-writing lesson data.

    pip install pythainlp==5.4.0 laonlp==1.3.0 khmer-nltk==1.6 pykakasi==2.3.0 -e .
    python scripts/bench_syllables.py ~/workspace/kaunghtetsan275/thai-writing

Raw syllable tools vs the thai-writing data. Gold count = romanisation hyphen parts.
Metrics per language: lossless (units join back to the text), count match vs hyphenated rom,
agreement with the app's final accepted split (data/lessons/syl), speed."""
import json
import re
import sys
import time
import warnings
from pathlib import Path
warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")
root = Path(sys.argv[1])

def th(w):
    from pythainlp.tokenize import syllable_tokenize
    return syllable_tokenize(w)
def lo(w):
    from laonlp import syllable_tokenize
    return syllable_tokenize(w)
def km(w):
    from khmernltk.utils.data import seg_kcc
    return seg_kcc(w)
def rl(lang):
    def f(w):
        from ricelang import tokenize
        return tokenize(w, lang=lang)
    return f
def zh(w): return list(w)
def ko(w): return list(w)
def ja(w):
    import pykakasi
    return [i["orig"] for i in pykakasi.kakasi().convert(w)]

TOOLS = {"th": ("pythainlp 5.4.0", th), "th ": ("ricelang th", rl("th")),
         "menu": ("pythainlp 5.4.0", th), "menu ": ("ricelang th", rl("th")),
         "lo": ("laonlp 1.3.0", lo), "lo ": ("ricelang lo", rl("lo")),
         "km": ("khmer-nltk seg_kcc", km), "km ": ("ricelang km", rl("km")), "my": ("ricelang mm", rl("mm")), "ksw": ("ricelang karen", rl("karen")),
         "zh": ("char split", zh), "ko": ("block split", ko), "ja": ("pykakasi", ja)}

def nospace(s): return re.sub(r"\s", "", s)

for code, (name, f) in TOOLS.items():
    code = code.strip()
    seg = json.loads((root / f"data/lessons/seg/{code}.json").read_text("utf8"))
    syl = json.loads((root / f"data/lessons/syl/{code}.json").read_text("utf8"))
    words = sorted({(t, r) for s in seg.values() for t, r in s if not t.startswith("{") and "_" not in t})
    f(words[0][0])  # warm up / model load
    t0 = time.perf_counter()
    out = {(t, r): f(t) for t, r in words}
    dt = (time.perf_counter() - t0) / len(words) * 1000
    lossless = sum(nospace("".join(u)) == nospace(t) for (t, r), u in out.items())
    hy = [(k, u) for k, u in out.items() if re.search(r"[-‐]", k[1])]
    cnt = sum(len([p for p in re.split(r"[-‐\s]", k[1]) if p]) == len(u) for k, u in hy)
    agree = n = 0
    for key, pairs in syl.items():
        t, r = key.split("\t")
        if (t, r) in out:
            n += 1
            agree += [p[0] for p in pairs] == out[(t, r)]
    print(f"{code:5} {name:20} words {len(words):3}  lossless {lossless}/{len(words)}  "
          f"rom-count {cnt}/{len(hy)}  =app-final {agree}/{n}  {dt:.2f} ms/word")
    bad = [(k[0], k[1], u) for k, u in hy if len([p for p in re.split(r'[-‐\s]', k[1]) if p]) != len(u)]
    for b in bad[:6]:
        print("     ", b)
