"""Compare ricelang's Thai, Lao and Khmer syllable splitting with other tools.

    pip install pythainlp==5.4.0 python-crfsuite laonlp==1.3.0 khmer-nltk==1.6 -e .
    python scripts/eval_syllables.py [th] [lo] [km]

Test data is downloaded into .cache/eval/ (not shipped with ricelang):
- Thai: the Han-solo syllable set, Zenodo 8196608 (CC-BY-4.0). PyThaiNLP's
  han_solo engine was trained on it, so its score there is optimistic.
- Lao: the word lists that come with LaoNLP. There is no Lao syllable gold
  data, so this reports text lost and agreement with LaoNLP.
- Khmer: seanghay/khmer-dictionary-44k on Hugging Face (Royal Academy
  dictionary, research use only), whose respellings mark spoken syllables:
  the score is how often the syllable count matches.
"""

import re
import sys
import time
import urllib.request
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ricelang import tokenize  # noqa: E402

CACHE = Path(__file__).resolve().parent.parent / ".cache/eval"


def fetch(url: str, name: str) -> Path:
    path = CACHE / name
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(url, path)
    return path


def thai() -> None:
    from pythainlp.tokenize import syllable_tokenize
    path = fetch("https://zenodo.org/api/records/8196608/files/han_solo_test.txt/content", "han_solo_test.txt")
    lines = [ln.rstrip("\n") for ln in path.read_text("utf-8").splitlines() if ln.strip()]
    gold = [[t for t in ln.split("|") if t.strip()] for ln in lines]
    texts = ["".join(ln.split("|")) for ln in lines]

    def spans(toks, thai_only):
        out, p = set(), 0
        for t in toks:
            t = "".join(t.split())
            if t:
                if not thai_only or re.fullmatch("[ก-๎]+", t):
                    out.add((p, p + len(t)))
                p += len(t)
        return out

    tools = {"ricelang": lambda t: tokenize(t, lang="th")}
    for eng in ("han_solo", "dict", "ssg"):
        tools[f"pythainlp {eng}"] = lambda t, e=eng: syllable_tokenize(t, engine=e)
    print(f"Thai: Han-solo test set, {len(lines)} lines. Syllable F1 (all tokens / Thai syllables only)")
    for name, f in tools.items():
        t0 = time.perf_counter()
        preds = [f(t) for t in texts]
        dt = time.perf_counter() - t0
        res = []
        for thai_only in (False, True):
            tp = fp = fn = 0
            for g, p in zip(gold, preds):
                G, P = spans(g, thai_only), spans(p, thai_only)
                tp, fp, fn = tp + len(G & P), fp + len(P - G), fn + len(G - P)
            pr, rc = tp / (tp + fp), tp / (tp + fn)
            res.append(2 * pr * rc / (pr + rc))
        print(f"  {name:20} {res[0]:.3f} / {res[1]:.3f}   {dt:.2f}s")


def lao() -> None:
    from importlib.resources import files

    from laonlp import syllable_tokenize
    corpus = files("laonlp").joinpath("corpus")
    words = set()
    for name in ("lao-wannaphong.txt", "lo_spellcheck_dict.txt", "Lao-Dictionary.txt"):
        for line in corpus.joinpath(name).read_text("utf-8").splitlines():
            w = line.split("\t")[0].strip()
            if w and re.fullmatch("[຀-໿]+", w):
                words.add(w)
    same = lost_l = lost_r = 0
    for w in words:
        a, b = tokenize(w, lang="lo"), syllable_tokenize(w)
        same += a == b
        lost_l += "".join(b) != w
        lost_r += "".join(a) != w
    print(f"Lao: {len(words)} LaoNLP dictionary words")
    print(f"  words with text lost: ricelang {lost_r}, LaoNLP {lost_l}")
    print(f"  same split as LaoNLP: {same} ({same / len(words):.1%})")


def khmer() -> None:
    from khmernltk.utils.data import seg_kcc
    path = fetch("https://huggingface.co/datasets/seanghay/khmer-dictionary-44k/resolve/main/pairs.tsv",
                 "khmer-dictionary-44k-pairs.tsv")
    counts: dict[str, set[int]] = {}
    for line in path.read_text("utf-8").splitlines():
        w, _, p = line.partition("\t")
        if p and re.fullmatch("[ក-៓]+", w):
            counts.setdefault(w, set()).add(len(p.strip("[]").split("-")))
    ok_r = sum(len(tokenize(w, lang="km")) in n for w, n in counts.items())
    ok_k = sum(len(seg_kcc(w)) in n for w, n in counts.items())
    print(f"Khmer: {len(counts)} dictionary words, syllable count matches the respelling")
    print(f"  ricelang {ok_r / len(counts):.1%}   khmer-nltk seg_kcc {ok_k / len(counts):.1%}")


which = sys.argv[1:] or ["th", "lo", "km"]
for lang, f in (("th", thai), ("lo", lao), ("km", khmer)):
    if lang in which:
        f()
