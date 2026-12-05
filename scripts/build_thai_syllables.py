"""Build ricelang/model/syllables_th.tsv: Thai syllables with frequencies.

    pip install pythainlp==5.4.0
    python scripts/build_thai_syllables.py

Sources (both CC0-1.0, from the PyThaiNLP corpus):
- syllables_th.txt: a list of 10,322 Thai syllables.
- tnc_freq.txt: word frequencies from the Thai National Corpus.

Every TNC word is split into syllables with the list (and the grammar for
anything outside it), and each listed syllable gets the word's frequency
added. Listed syllables never seen keep count 0.

Some entries are really two syllables (วิทยา = วิท|ยา, เวลา = เว|ลา).
Dropping them, or making them dearer, was tried; both scored worse on the
Han-solo set, which keeps many such words whole, so the list stays as is.
"""

import sys
from collections import Counter
from importlib.resources import files
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ricelang import syllable as S  # noqa: E402

corpus = files("pythainlp").joinpath("corpus")
syllables = set(corpus.joinpath("syllables_th.txt").read_text("utf-8").split())

valid = [(S._SetPattern(frozenset(syllables)), 1.0), (S._TH_GRAMMAR, 1.4)]
counts: Counter[str] = Counter({w: 0 for w in syllables})
for line in corpus.joinpath("tnc_freq.txt").read_text("utf-8").splitlines():
    word, _, n = line.partition("\t")
    if not word or not n.isdigit():
        continue
    for syl in S._scan(word, S._TH_SCRIPT, valid, 12, S._TH_ATTACH):
        if syl in syllables:
            counts[syl] += int(n)


out = Path(__file__).resolve().parent.parent / "ricelang/model/syllables_th.tsv"
with out.open("w", encoding="utf-8", newline="\n") as f:
    f.write("# Thai syllables and frequencies. Built by scripts/build_thai_syllables.py\n")
    f.write("# from PyThaiNLP's syllables_th.txt and tnc_freq.txt (both CC0-1.0).\n")
    for w, n in sorted(counts.items(), key=lambda x: (-x[1], x[0])):
        f.write(f"{w}\t{n}\n")
print(f"wrote {len(counts)} syllables to {out}", file=sys.stderr)
