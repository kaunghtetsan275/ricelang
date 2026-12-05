"""Grammar-based syllable splitting for Thai, Lao and Khmer.

Every splitter here is lossless: joining the tokens gives back the input
without its whitespace. Text outside the script (digits, Latin words,
punctuation) is kept as its own tokens, and a script character the grammar
can't place is kept too, attached to the syllable before it or on its own,
never dropped.

How a run of script text is split: each language has a regex that fully
matches one valid syllable. At every position all valid syllables (up to
`maxlen` characters) are candidates, and a shortest-path search picks the
split with the fewest characters left outside a syllable, then the fewest
syllables. So a consonant goes to the syllable where it makes the whole run
valid: ຄຳບອກ is ຄຳ|ບອກ, not ຄຳບ|ອກ.
"""

from __future__ import annotations

import re

_DIGITS = "0-9๐-๙໐-໙០-៩"
_LATIN = "A-Za-zÀ-ɏ"
_OTHER = re.compile(
    r"\s+"
    rf"|[{_LATIN}0-9]*[{_LATIN}][{_LATIN}0-9]*(?:[-'’][{_LATIN}0-9]+)*"   # words: OK, 4u2, HR-V, don't
    rf"|[{_DIGITS}]+(?:[.,:/\-][{_DIGITS}]+)*"            # 30, 3.5, 1,000, 10:30, 088-888-8888
    r"|([^\w\s])\1+"                                     # a run of one punctuation mark: ..., !!
    r"|.[︎️🏻-🏿]*(?:‍.[︎️🏻-🏿]*)*"  # emoji sequences
)

# Costs for the shortest-path split.
_SYLLABLE = 1
_ATTACH = 20   # a character the grammar can't place, glued to the syllable before
_ALONE = 100   # ... or kept on its own
_REPEAT = 0.6  # a letter typed again to stretch a word, glued to it


def _split_run(run: str, valid: list[tuple], maxlen: int, attach: re.Pattern, penalty=None) -> list[str]:
    n = len(run)
    INF = float("inf")
    best = [INF] * (n + 1)
    back: list[tuple[int, str]] = [(0, "")] * (n + 1)  # (start, kind)
    best[0] = 0
    for i in range(n):
        if best[i] == INF:
            continue
        for j in range(i + 1, min(n, i + maxlen) + 1):
            for pat, cost, *end_only in valid:
                if end_only and end_only[0] and j != n:
                    continue
                if pat.fullmatch(run, i, j):
                    c = best[i] + (cost(run[i:j]) if callable(cost) else cost)
                    if penalty:
                        c += penalty(run, i, j)
                    if c < best[j]:
                        best[j], back[j] = c, (i, "syl")
                    break
        if i > 0 and run[i] == run[i - 1] and not run[i].isdigit():
            kind, c = "attach", best[i] + _REPEAT       # stretched: มากก, โว้ยย
        elif i > 0 and attach.match(run, i):
            kind, c = "attach", best[i] + _ATTACH
        else:
            kind, c = "alone", best[i] + _ALONE
        if c < best[i + 1]:
            best[i + 1], back[i + 1] = c, (i, kind)
    pieces: list[tuple[str, str]] = []
    j = n
    while j > 0:
        i, kind = back[j]
        pieces.append((run[i:j], kind))
        j = i
    out: list[str] = []
    for piece, kind in reversed(pieces):
        if kind == "attach" and out:
            out[-1] += piece
        else:
            out.append(piece)
    return out


def _scan(text: str, script: str, valid: list[tuple], maxlen: int, attach: re.Pattern,
          penalty=None, post=None) -> list[str]:
    run_re = re.compile(f"[{script}]+")
    out: list[tuple[str, int, bool]] = []   # (token, start, is script text)
    i, n = 0, len(text)
    while i < n:
        m = run_re.match(text, i)
        if m:
            k = i
            for tok in _split_run(m.group(), valid, maxlen, attach, penalty):
                out.append((tok, k, True))
                k += len(tok)
            i = m.end()
            continue
        m = _OTHER.match(text, i)
        if not m.group().isspace():
            out.append((m.group(), i, False))
        i = m.end()
    out = _merge_stretched(out)
    if post:
        out = post(out)
    return [t for t, _, _ in out]


def _merge_stretched(toks: list[tuple[str, int, bool]]) -> list[tuple[str, int, bool]]:
    """Glue a run of one repeated letter to the syllable it stretches: มากก,
    แล้วววว, ไปปป stay whole."""
    res: list[tuple[str, int, bool]] = []
    for tok, start, script in toks:
        if (script and res and res[-1][2] and res[-1][1] + len(res[-1][0]) == start
                and len(set(tok)) == 1 and res[-1][0].endswith(tok[0])):
            res[-1] = (res[-1][0] + tok, res[-1][1], True)
        else:
            res.append((tok, start, script))
    return res


# ---------------------------------------------------------------- Lao
#
# Lao spelling writes every vowel, so a syllable needs one. Shapes:
#   [ຫ]C[ຼ|glide] vowel-signs/letters [final] [cancelled consonant ໌]
#   ເ/ແ/ໂ/ໃ/ໄ + [ຫ]C[ຼ|ວ] + what may follow that pre-vowel + [final]
# A consonant that can't be placed (loanword finals written without ໌,
# such as ໄພຣເວດ) is glued to the syllable before.

_LO_C = "ກຂຄງຈສຊຍດຕຖທນບປຜຝພຟມຢຣລວຫອຮໜໝໞໟ"
_LO_T = "[່-໋]"                       # tone marks
_lo_onset = f"(?:ຫ(?=[ງຍນມລວຣ]))?[{_LO_C}]ຼ?"
_lo_final = "(?:[ກງຍດນມບວ]|[ຈສຊພຟລຣ](?=໌))?(?:[" + _LO_C + "]໌)?"
_lo_end = "[ໆຯ]?"


def _tv(v: str) -> str:
    """Vowel sign `v` with a tone mark on either side (both orders are typed)."""
    return f"(?:{v}{_LO_T}?|{_LO_T}{v})"


_LO_PLAIN = (
    f"{_lo_onset}{{glide}}"
    "(?:"
    + _tv("[ຸູ]") + f"{_lo_final}"                 # ຸ ູ
    + "|" + _tv("[ິີຶື]") + f"{_lo_final}"  # ິ ີ ຶ ື
    + "|" + _tv("ັ") + f"(?:ວ|ຽ)?{_lo_final}"            # ັ  (ັວ, ັຽ)
    + "|" + _tv("ົ") + f"(?:ວະ|ວ{_lo_final}|{_lo_final})"              # ົ  (ົວ)
    + "|" + _tv("ໍ") + f"າ?{_lo_final}"                  # ໍ  (ບໍ່, ຂໍ)
    + f"|{_LO_T}?ະ"                                         # ະ  (no final)
    + f"|{_LO_T}?ຳ"                                         # ຳ
    + f"|{_LO_T}?າ{_lo_final}"
    + f"|{_LO_T}?ອ{_lo_final}"
    + f"|{_LO_T}?ວ{_lo_final}"                               # ສວນ
    + f"|{_LO_T}?ຽ{_lo_final}"                               # ລຽນ
    + f"){_lo_end}"
)
_LO_PRE = (
    f"(?:ເ{_lo_onset}ວ?(?:"
    + _tv("ົ") + "າ"                                   # ເ-ົາ
    + f"|{_LO_T}?າະ|{_LO_T}?ະ"                              # ເ-າະ, ເ-ະ
    + "|" + _tv("ັ") + f"{_lo_final}"                  # ເ-ັ-
    + "|" + _tv("[ິີ]") + f"ຍ?{_lo_final}"        # ເ-ິ, ເ-ີ, ເ-ີຍ
    + "|" + _tv("[ຶື]") + f"ອ{_lo_final}"         # ເ-ືອ
    + f"|{_LO_T}?ຍ{_lo_final}|{_LO_T}?ອ{_lo_final}|{_LO_T}?ຽ{_lo_final}"
    + f"|{_LO_T}?{_lo_final}"                              # ເ-  (ເຮັດ is above)
    + ")"
    + f"|ແ{_lo_onset}ວ?(?:{_LO_T}?ະ|" + _tv("ັ") + f"{_lo_final}|{_LO_T}?{_lo_final})"
    + f"|ໂ{_lo_onset}ວ?(?:{_LO_T}?ະ|{_LO_T}?{_lo_final})"
    + f"|[ໃໄ]{_lo_onset}ວ?{_LO_T}?{_lo_final}"
    + f"){_lo_end}"
)
_LO_GLIDE = "(?<=[ກຂຄງຈຊດຕຖທບ-ຟສຮ])[ລວຣ](?=[ັິ-ູົ່-໋ະາຳຽອ])"  # ກວ່າ, ຄວາມ, ກວຽນ, ຕຣອນ: after a stop or fricative
# A glide cluster costs a little more, so ຈິດ|ວິ beats ຈິ|ດວິ.
_LO_VALID = [
    (re.compile(f"(?:{_LO_PLAIN.format(glide='')}|{_LO_PRE})"), 1.0),
    (re.compile(_LO_PLAIN.format(glide=_LO_GLIDE)), 1.6),
]
_LO_SCRIPT = "ກ-໏ໜ-ໟ"
_LO_ATTACH = re.compile(f"[{_LO_SCRIPT}]")


def syllables_lao(text: str) -> list[str]:
    """Split Lao text into syllables: ``ສະບາຍດີ`` -> ``['ສະ', 'ບາຍ', 'ດີ']``."""
    return _scan(text, _LO_SCRIPT, _LO_VALID, 9, _LO_ATTACH)


# ---------------------------------------------------------------- Khmer
#
# A Khmer syllable: an onset (consonant with up to two subscripts, an
# optional register shifter or robat; or an independent vowel), an
# optional dependent vowel (else the inherent one), signs, and an optional
# final consonant, which may carry a silent subscript (ច័ន្ទ, មិត្ត,
# សុក្រ) or a killer/silencer mark. A bare consonant is a syllable of its
# own, so ក្រហម is ក្រ|ហម and កកកុញ is កក|កុញ.

_KM_C = "\u1780-\u17A2"
_KM_IV = "\u17A3-\u17B3"
_KM_SUB = f"\u17D2[{_KM_C}]"
_KM_DV = "[\u17B6-\u17C5]"
_KM_SIGN = "[\u17C6-\u17C8]"
_KM_MARK = "[\u17C9-\u17D1\u17DD]"     # shifters, bantoc, robat, toandakhiat, ...
_km_onset = f"(?:[{_KM_C}](?:{_KM_SUB}){{0,2}}|[{_KM_IV}](?:{_KM_SUB})?)"
_km_vowel = f"{_KM_MARK}*(?:{_KM_DV}{_KM_MARK}*){{1,2}}ំ?{_KM_MARK}*|{_KM_MARK}*ំ{_KM_MARK}*"
_km_vowel_shut = f"{_KM_MARK}*(?:{_KM_DV}{_KM_MARK}*){{0,2}}[ះៈ]{_KM_MARK}*"   # ះ ៈ end the syllable
_km_novowel = f"{_KM_MARK}*"
# A final may carry a silent subscript (មិត្ត, កិច្ចការ), but not one that
# usually starts an onset cluster (ប្រ, ខ្យ, ខ្វ, ក្ល, ខ្ម, ស្ន) -- except at
# the end of a word (សុក្រ, ពេទ្យ, អាទិត្យ).
_km_final = f"[{_KM_C}](?:្[^រយវលមនងញ្])?{_KM_MARK}*"
_km_final_end = f"[{_KM_C}](?:{_KM_SUB})?[ិុ]?{_KM_MARK}*"   # ...also ភក្តិ, ហេតុ-like silent vowel
_KM_VALID = [
    (re.compile(f"{_km_onset}(?:{_km_vowel})(?:{_km_final})?"), 1.0),
    (re.compile(f"{_km_onset}(?:{_km_vowel_shut}|{_km_novowel})"), 1.0),
    # closed syllable with the inherent vowel (ហម, កក). On a tie the
    # consonant pair stays together: បុ|រស, បៃ|តង.
    (re.compile(f"{_km_onset}{_km_novowel}{_km_final}"), 1.0),
    (re.compile(f"{_km_onset}(?:{_km_vowel}|{_km_novowel})(?:{_km_final_end})"), 1.05, True),
]
_KM_NASAL = "ងញណនម"   # ង ញ ណ ន ម


def _km_penalty(run: str, i: int, j: int) -> float:
    """A bare final right before a nasal+consonant or doubled cluster (ង្ក,
    ន្ត, ប្ប): that cluster's first consonant is the spoken final, so the
    bare consonant before it is a syllable of its own (មា|ប|ង្កើត)."""
    if j + 1 < len(run) and run[j + 1] == "្" and "ក" <= run[j - 1] <= "អ" and j - 1 > i:
        c1, c2 = run[j], run[j + 2] if j + 2 < len(run) else ""
        if c1 in _KM_NASAL or c1 == c2:
            return 1.5
    return 0.0


_KM_SCRIPT = "\u1780-\u17D3\u17DD"
_KM_ATTACH = re.compile(f"[{_KM_SCRIPT}]")


def syllables_khmer(text: str) -> list[str]:
    """Split Khmer text into syllables: ``សប្បាយ`` -> ``['ស', 'ប្បាយ']``."""
    return _scan(text, _KM_SCRIPT, _KM_VALID, 12, _KM_ATTACH, _km_penalty)


# ---------------------------------------------------------------- Thai
#
# Thai spelling leaves vowels unwritten (ตลาด, ถนน), so grammar alone can't
# split it. Syllables in the bundled syllable list (PyThaiNLP's
# syllables_th.txt, CC0) are preferred; the grammar below covers names and
# loanwords outside it, at a higher cost. ๆ and ฯ are their own tokens.

_TH_C = "ก-ฮ"
_TH_T = "[่-๋]"                          # tone marks
_th_onset = f"(?:[หอ](?=[งญนมยรลว]))?[{_TH_C}](?:[รลว](?=[ะ-ฺ็-๋าำ]))?"
# After เ แ โ the vowel is already written, so a true cluster (กร กล กว ...)
# may come straight before the final: เคลม, เปลง, โกรธ.
_th_onset_pre = f"(?:[หอ](?=[งญนมยรลว]))?(?:[กขคตปพผบดฟท][รลว]|[{_TH_C}])"
_th_final = f"(?:(?:[{_TH_C}]์)?[{_TH_C}](?:[{_TH_C}]{{0,2}}[ิุ]?์)?)"   # จันทร์, ซอฟท์, ศักดิ์
_th_rue = "[ฤฦ]ๅ?"                   # ฤ ฦ (ๅ)


def _thv(v: str) -> str:
    return f"(?:{v}{_TH_T}?|{_TH_T}{v})"


_TH_GRAMMAR = re.compile(
    "(?:"
    f"{_th_onset}(?:"
    + _thv("ั") + f"(?:ว{_th_final}?|{_th_final})"               # กัน, ตัว
    + "|" + _thv("[ิีุู]") + f"{_th_final}?"         # ิ ี ุ ู
    + "|" + _thv("[ึื]") + f"อ?{_th_final}?"                  # ึ ื (มือ)
    + f"|็{_TH_T}?{_th_final}?"                                   # ก็
    + f"|{_TH_T}?(?:า{_th_final}?|ำ|ะ|อ{_th_final}?|ว{_th_final}|{_th_final})"
    + f"|{_th_rue}{_th_final}?"                                        # กฤษ
    + ")"
    + f"|เ{_th_onset_pre}(?:{_TH_T}?าะ?|{_TH_T}?ะ|็{_th_final}"
    + "|" + _thv("ี") + f"ย{_th_final}?"                         # เ-ีย
    + "|" + _thv("ื") + f"อ{_th_final}?"                         # เ-ือ
    + "|" + _thv("ิ") + f"{_th_final}?"                          # เ-ิ
    + f"|{_TH_T}?อะ?|{_TH_T}?{_th_final}?)"
    + f"|(?:แ|เเ){_th_onset_pre}(?:็{_th_final}|{_TH_T}?ะ|{_TH_T}?{_th_final}?)"
    + f"|โ{_th_onset_pre}{_TH_T}?(?:ะ|{_th_final})?"
    + f"|[ใไ]{_th_onset}{_TH_T}?(?:ย)?"
    + f"|{_th_rue}{_TH_T}?{_th_final}?"
    + ")"
)
_TH_SCRIPT = "ก-ฮะ-ฺเ-ๅ็-๎"
_TH_ATTACH = re.compile(f"[{_TH_SCRIPT}]")


class _SetPattern:
    """Duck-types `re.Pattern.fullmatch(text, i, j)` over a set of strings."""

    def __init__(self, words: frozenset[str]):
        self.words = words

    def fullmatch(self, text: str, i: int, j: int):
        return text[i:j] in self.words or None


_th_valid: list[tuple] | None = None
_TH_FREQ_WEIGHT = 0.05  # tuned on the Han-solo train split
_TH_UNSEEN = 1.25        # cost of a listed syllable never seen in the TNC
_TH_GRAMMAR_COST = 2.0   # cost of a syllable only the grammar knows


# A listed syllable ending in two consonants with no silencer (มังส, a Pali
# form) usually lends its last consonant to the next syllable: มัง|สวิ|รัติ.
_TH_TWO_FINALS = re.compile(f"[ั-ฺาำ็-๋](?![ยวอ])[{_TH_C}][{_TH_C}]$")  # not ย ว อ, which are vowels there
_TH_ODD_COST = 1.0   # tuned on the Han-solo set
# A listed syllable starting with s + stop (สปอร์ต, สกี) is a loanword
# cluster; mid-word the ส more often ends the syllable before: พาส|ปอร์ต.
_TH_S_CLUSTER = re.compile("ส[กคตทปพ]")
_TH_S_COST = 0.9     # tuned on the Han-solo set


def _th_penalty(run: str, i: int, j: int) -> float:
    return _TH_S_COST if i > 0 and _TH_S_CLUSTER.match(run, i) else 0.0


def _thai_valid() -> list[tuple]:
    global _th_valid
    if _th_valid is None:
        import math
        from importlib.resources import files
        counts: dict[str, int] = {}
        for line in files("ricelang").joinpath("model/syllables_th.tsv").read_text("utf-8").splitlines():
            if line and not line.startswith("#"):
                w, _, n = line.partition("	")
                counts[w] = int(n)
        top = max(counts.values())
        # rounded so the JS port, which ships these costs, gets the same numbers
        cost = {w: round((1.0 + _TH_FREQ_WEIGHT * math.log((top + 1) / (n + 1))) if n else _TH_UNSEEN, 4)
                for w, n in counts.items()}
        for w in cost:
            if _TH_TWO_FINALS.search(w):
                cost[w] = round(cost[w] + _TH_ODD_COST, 4)
        _th_valid = [(_SetPattern(frozenset(cost)), cost.__getitem__), (_TH_GRAMMAR, _TH_GRAMMAR_COST)]
    return _th_valid


_TH_ABBREV = re.compile("[ก-ฮ]{1,4}")


def _thai_post(toks: list[tuple[str, int, bool]]) -> list[tuple[str, int, bool]]:
    """Keep the dot of an abbreviation (น., รพ., พนง.) with it: Thai
    letters with no vowel, then a dot right after."""
    res: list[tuple[str, int, bool]] = []
    for tok, start, script in toks:
        if (tok == "." and res and res[-1][2] and res[-1][1] + len(res[-1][0]) == start
                and _TH_ABBREV.fullmatch(res[-1][0])):
            res[-1] = (res[-1][0] + tok, res[-1][1], True)
        else:
            res.append((tok, start, script))
    return res


def syllables_thai(text: str) -> list[str]:
    """Split Thai text into written syllables: ``สวัสดี`` -> ``['สวัส', 'ดี']``."""
    return _scan(text, _TH_SCRIPT, _thai_valid(), 12, _TH_ATTACH, _th_penalty, post=_thai_post)


# ---------------------------------------------------------------- Thai, spoken
#
# A written Thai syllable can hold a spoken syllable whose vowel isn't
# written: สวัส is sa-wat, ตลาด ta-laat. Spelling shows where: two consonants
# at the start that are neither a true cluster (กร, คล, ...), a leading ห/อ
# (หน, อย) nor a silent-ร pair (จร, สร) mean the first one carries a hidden
# vowel. It splits off when the rest is a syllable of its own: ส|วัส, ต|ลาด,
# ข|โมย, ถ|นน. With a written vowel in front (แสดง = sa-daeng) the two
# spoken syllables' letters interleave, so the piece stays whole and counts
# two. A letter read twice (สุขภาพ = suk-kha-phaap) needs word knowledge
# and isn't handled.

_TH_CLUSTER = re.compile(
    "[กขค][รลว]|[ปพ][รล]|ตร|ผล|[บดฟ][รล]|ทร"   # true clusters (บร ดร ฟร in loans; ทร = s)
    "|[จซศส]ร"                                   # silent ร: จริง, สร้าง
    "|ห[งญนมยรลว]|อย"                            # leading ห/อ: one syllable
)
_TH_CONS = re.compile("[ก-ฮ]")
_TH_PRE = "เแโใไ"


# Letters that aren't read: C์ (with ิ/ุ, or two consonants: ทร์), and a
# final ร after a consonant (เพชร, เมตร).
_TH_SILENT = re.compile("[ก-ฮ]{1,2}[ิุ]?์|(?<=[ก-ฮ])ร$")


def _th_hidden(c1: str, c2: str, rest: str, pre: bool = False) -> bool:
    """Does consonant `c1`, followed by consonant `c2`, carry a hidden vowel?
    `rest` is the syllable left once `c1` is taken out."""
    if not _TH_CONS.fullmatch(c2) or c2 in "อฤฦ" or _TH_CLUSTER.fullmatch(c1 + c2):   # กฤษ: ฤ is a vowel
        return False
    heard = _TH_SILENT.sub("", rest)
    tail = heard[heard.index(c2) + 1:] if c2 in heard else ""   # องค์, แพทย์, เพชร: c2 is the final
    if (not tail and not (pre and rest[0] in "ใไ" and c2 != "ย")) or tail.startswith("ร") and c2 == "ร":   # สม; ไสว but ไทย; กรรม
        return False
    if c2 == "ว" and _TH_CONS.fullmatch(tail):        # สวน: ว is the vowel -ua-
        return False
    return bool(_TH_GRAMMAR.fullmatch(rest))


def _th_spoken(syl: str) -> list[tuple[str, int]]:
    if len(syl) > 2 and _TH_CONS.fullmatch(syl[0]):
        c1, rest = syl[0], syl[1:]
        if rest[0] in _TH_PRE and len(rest) > 1:                 # ข|โมย, ม|โน
            hidden = _TH_GRAMMAR.fullmatch(rest) and not _TH_CLUSTER.fullmatch(c1 + rest[1])
        else:
            hidden = _th_hidden(c1, rest[0], rest)
        if hidden:
            return [(c1, 1)] + _th_spoken(rest)
    if len(syl) > 2 and syl[0] in _TH_PRE and _TH_CONS.fullmatch(syl[1]):
        if _th_hidden(syl[1], syl[2], syl[0] + syl[2:], pre=True):   # แสดง, เสมอ, ไสว
            return [(syl, 2)]
    return [(syl, 1)]


def spoken_thai(text: str) -> list[tuple[str, int]]:
    """Split Thai text into spoken syllables, as written pieces with the
    number of spoken syllables each holds: ``สวัสดี`` -> ``[('ส', 1),
    ('วัส', 1), ('ดี', 1)]``; ``แสดง`` -> ``[('แสดง', 2)]``. ๆ repeats
    the syllable before it and counts the same; other non-Thai tokens count
    0."""
    out: list[tuple[str, int]] = []
    prev = 0   # spoken syllables in the last written syllable
    for tok in syllables_thai(text):
        if tok.endswith(".") and _TH_ABBREV.fullmatch(tok[:-1]):   # ตม. is read letter by letter
            pieces = [(c, 1) for c in tok[:-2]] + [(tok[-2:], 1)]
            prev = len(pieces)
            out += pieces
        elif _TH_CONS.match(tok) or tok[:1] in _TH_PRE:
            pieces = _th_spoken(tok)
            prev = sum(n for _, n in pieces)
            out += pieces
        elif tok == "ๆ":
            out.append((tok, prev))
        else:
            out.append((tok, 0))
            prev = 0
    return out
