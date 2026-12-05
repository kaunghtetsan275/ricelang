"""Syllable tokenizer: final consonants with dot below (U+1037) and asat."""

import pytest

from ricelang import tokenize

DOT, ASAT = "့", "်"

CASES = [
    ("ကြည့်", ["ကြည့်"]),
    ("စောင့်", ["စောင့်"]),
    ("မုန့်ဟင်းခါး", ["မုန့်", "ဟင်း", "ခါး"]),
    ("မထည့်ပါနဲ့", ["မ", "ထည့်", "ပါ", "နဲ့"]),
    # stacked consonants and kinzi stay one unit
    ("ကိစ္စ", ["ကိစ္စ"]),
    ("မင်္ဂလာ", ["မင်္ဂ", "လာ"]),
    ("မလုပ်တတ်ဘူး", ["မ", "လုပ်", "တတ်", "ဘူး"]),
]


@pytest.mark.parametrize("text,expected", CASES)
def test_burmese_dot_below_then_asat(text, expected):
    assert tokenize(text) == expected


@pytest.mark.parametrize("text,expected", CASES)
def test_burmese_asat_then_dot_below(text, expected):
    def swap(s):
        return s.replace(DOT + ASAT, ASAT + DOT)

    assert tokenize(swap(text)) == [swap(t) for t in expected]


@pytest.mark.parametrize(
    "text,lang,expected",
    [
        ("ကြည့်", "mon", ["ကြည့်"]),
        ("ကြည့်လောင့်", "mon", ["ကြည့်", "လောင့်"]),
        ("မင့်သုင်", "shan", ["မင့်", "သုင်"]),
    ],
)
def test_mon_shan_dot_below_then_asat(text, lang, expected):
    assert tokenize(text, lang=lang) == expected
