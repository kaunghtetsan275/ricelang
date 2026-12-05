"""Thai, Lao and Khmer syllable splitting (tokenize lang="th" / "lo" / "km")."""

import re

import pytest

from ricelang import tokenize


def lossless(text, lang):
    return "".join(tokenize(text, lang=lang)) == re.sub(r"\s", "", text)


# ---------------------------------------------------------------- Lao

@pytest.mark.parametrize("text,expected", [
    ("ສະບາຍດີ", ["ສະ", "ບາຍ", "ດີ"]),
    ("ຂອບໃຈ", ["ຂອບ", "ໃຈ"]),
    ("ພາສາລາວໃນປັດຈຸບັນ", ["ພາ", "ສາ", "ລາວ", "ໃນ", "ປັດ", "ຈຸ", "ບັນ"]),
    ("ຄຳບອກ", ["ຄຳ", "ບອກ"]),             # a final goes where the rest stays valid
    ("ມະນຸດວານອນ", ["ມະ", "ນຸດ", "ວາ", "ນອນ"]),
    ("ຈິດວິທະຍາ", ["ຈິດ", "ວິ", "ທະ", "ຍາ"]),
    ("ຄວາມ", ["ຄວາມ"]),                    # glide cluster
    ("ທຳຂວັນ", ["ທຳ", "ຂວັນ"]),
    ("ເຮືອນແລ້ວເບິ່ງໃຫຍ່ຫຼາຍ", ["ເຮືອນ", "ແລ້ວ", "ເບິ່ງ", "ໃຫຍ່", "ຫຼາຍ"]),
    ("ເຈົ້າ", ["ເຈົ້າ"]),
    ("ໜີບຜົມ", ["ໜີບ", "ຜົມ"]),            # ໜ ໝ
    ("ອາເມລິກາ", ["ອາ", "ເມ", "ລິ", "ກາ"]),
])
def test_lao(text, expected):
    assert tokenize(text, lang="lo") == expected


@pytest.mark.parametrize("text,expected", [
    # LaoNLP 1.3.0 drops all of these, or part of them
    ("ຫຍັງ?", ["ຫຍັງ", "?"]),
    ("ມື້ນີ້ 10 ໂມງ", ["ມື້", "ນີ້", "10", "ໂມງ"]),
    ("ສະບາຍດີ, ເຈົ້າ", ["ສະ", "ບາຍ", "ດີ", ",", "ເຈົ້າ"]),
    ("ເຄສ", ["ເຄສ"]),
    ("ກິເລສ", ["ກິ", "ເລສ"]),
    ("ໄພຣເວດ", ["ໄພຣ", "ເວດ"]),            # loanword final without ໌
])
def test_lao_keeps_everything(text, expected):
    assert tokenize(text, lang="lo") == expected


# ---------------------------------------------------------------- Khmer

@pytest.mark.parametrize("text,expected", [
    ("សប្បាយ", ["ស", "ប្បាយ"]),
    ("ក្រហម", ["ក្រ", "ហម"]),
    ("កក", ["កក"]),
    ("ច័ន្ទ", ["ច័ន្ទ"]),                  # silent subscript final
    ("មិត្ត", ["មិត្ត"]),
    ("អាទិត្យ", ["អា", "ទិត្យ"]),
    ("ស្ត្រី", ["ស្ត្រី"]),
    ("យន្តហោះ", ["យន្ត", "ហោះ"]),
    ("សុក្រ", ["សុក្រ"]),
    ("បុរស", ["បុ", "រស"]),
    ("បៃតង", ["បៃ", "តង"]),
    ("ប្រពន្ធ", ["ប្រ", "ពន្ធ"]),
    ("មាបង្កើត", ["មា", "ប", "ង្កើត"]),     # bare consonant before ង្ក
    ("សេដ្ឋកិច្ចក្រៅប្រព័ន្ធ", ["សេដ្ឋ", "កិច្ច", "ក្រៅ", "ប្រ", "ព័ន្ធ"]),
    ("ឱ្យ", ["ឱ្យ"]),
    ("សួស្តី សប្បាយទេ?", ["សួ", "ស្តី", "ស", "ប្បាយ", "ទេ", "?"]),
])
def test_khmer(text, expected):
    assert tokenize(text, lang="km") == expected


# ---------------------------------------------------------------- Thai

@pytest.mark.parametrize("text,expected", [
    ("สวัสดีครับ", ["สวัส", "ดี", "ครับ"]),
    ("ผัดกะเพรา", ["ผัด", "กะ", "เพรา"]),
    ("ประเทศไทย", ["ประ", "เทศ", "ไทย"]),
    ("ตลาด", ["ตลาด"]),                    # written syllable: the hidden vowel stays inside
    ("บอกว่า", ["บอก", "ว่า"]),
    ("ซอฟท์แอนด์เซฟ", ["ซอฟท์", "แอนด์", "เซฟ"]),
    ("จริงๆ", ["จริง", "ๆ"]),
    ("กรุงเทพฯ", ["กรุง", "เทพ", "ฯ"]),
    ("มากกก", ["มากกก"]),                  # stretched
    ("โว้ยย", ["โว้ยย"]),
    ("ไป รพ. กัน", ["ไป", "รพ.", "กัน"]),   # abbreviation keeps its dot
    ("ราคา 1,500 บาท!!", ["รา", "คา", "1,500", "บาท", "!!"]),
    ("เคลม", ["เคลม"]),                    # cluster after a pre-vowel
    ("มังสวิรัติ", ["มัง", "สวิ", "รัติ"]),
    ("พาสปอร์ต", ["พาส", "ปอร์ต"]),         # silent ร์ before the final
    ("เพนิซิลลิน", ["เพ", "นิ", "ซิล", "ลิน"]),
])
def test_thai(text, expected):
    assert tokenize(text, lang="th") == expected


# ---------------------------------------------------------------- all three

MIXED = {
    "th": "โทร 088-888-8888 ได้เลยค่ะ 😂👍🏻 iPhone15 ... (ด่วน!)",
    "lo": "ລາຄາ 3.500 ກີບ, OK? ໄປໃສ... (ດ່ວນ!) ໆ",
    "km": "តម្លៃ ៥០០០ រៀល! Hello, សួស្តី។ យឺតៗ",
}


@pytest.mark.parametrize("lang", ["th", "lo", "km"])
def test_lossless(lang):
    assert lossless(MIXED[lang], lang)
    assert all(t.strip() == t and t for t in tokenize(MIXED[lang], lang=lang))


@pytest.mark.parametrize("lang", ["th", "lo", "km"])
def test_other_text(lang):
    toks = tokenize(MIXED[lang], lang=lang)
    for t in {"th": ["088-888-8888", "iPhone15", "...", "👍🏻", "!"],
              "lo": ["3.500", "OK", "?", "...", "!"],
              "km": ["៥០០០", "Hello", ",", "។"]}[lang]:
        assert t in toks


@pytest.mark.parametrize("alias,lang", [("thai", "th"), ("tha", "th"), ("lao", "lo"), ("khmer", "km"), ("khm", "km")])
def test_aliases(alias, lang):
    text = {"th": "สวัสดี", "lo": "ສະບາຍດີ", "km": "សប្បាយ"}[lang]
    assert tokenize(text, lang=alias) == tokenize(text, lang=lang)


def test_empty():
    assert tokenize("", lang="th") == [] and tokenize("   ", lang="lo") == []
